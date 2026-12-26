"""Source-derived straight-line evidence shared by search and publication.

Each detected segment has its own transverse intensity profile. Its contribution
does not shrink with the fraction of the canvas occupied by the stroke.
"""
from functools import lru_cache
from copy import deepcopy
import hashlib

import cv2
import numpy as np


def _gray(image):
    # Channel-order independent: callers use both RGB and BGR.
    return np.rint(np.mean(np.asarray(image, dtype=float), axis=2)).astype('uint8')


def _profile(gray, maps):
    patch = cv2.remap(np.asarray(gray,dtype='float32'), *maps, cv2.INTER_LINEAR)
    baseline = np.linspace(0., 1., patch.shape[1])[None, :]
    if patch.ndim == 3:
        baseline = baseline[:,:,None]
    return patch - (patch[:, :1]*(1-baseline) + patch[:, -1:]*baseline)


def _core_signature(pixels, maps):
    patch = cv2.remap(np.asarray(pixels,dtype='float32'), *(np.asarray(m,dtype='float32') for m in maps), cv2.INTER_LINEAR)
    return np.concatenate((patch[:,2]-patch[:,0],
                           2*patch[:,1]-patch[:,0]-patch[:,2]),axis=-1)


def _detect(gray):
    """Analyse tiny rasters at a useful detector scale, without inventing ink."""
    scale = max(1., min(4., 96/max(1,min(gray.shape))))
    enlarged = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC) if scale>1 else gray
    # Require the detector's statistical support as well as its geometric fit.
    # JPEG ringing on a pale curved rim can otherwise form short, oblique
    # segments that do not correspond to a source stroke.
    detected = cv2.createLineSegmentDetector(cv2.LSD_REFINE_ADV).detect(enlarged)[0]
    return [] if detected is None else (detected[:,0].reshape(-1,2,2)+.5)/scale-.5


class LineEvidence:
    def __init__(self, image):
        gray = _gray(image)
        source_pixels=np.asarray(image,dtype='float32')
        self.shape = gray.shape
        self.lines = []
        # LSD estimates local segments directly, including blurred/low-contrast
        # strokes which a single fixed Canny threshold can miss.
        # Equal mean brightness does not imply equal colour. Search channels
        # separately as well, and measure profiles in the original channels.
        channels = {}
        for channel in (gray, *np.moveaxis(np.asarray(image,dtype='uint8'),2,0)):
            # Exact positive affine intensity changes have identical geometry.
            # Keep the strongest representative; ADV significance estimation
            # on flat, high-contrast regions can be much costlier than rendering.
            shifted = channel.astype('int16')-int(channel.min())
            divisor = max(1,int(np.gcd.reduce(np.unique(shifted))))
            key = (shifted//divisor).astype('uint8').tobytes()
            if key not in channels or np.ptp(channel)>np.ptp(channels[key]):
                channels[key] = channel
        detected = [points for channel in channels.values() for points in _detect(channel)]
        if not len(detected):
            return
        h, w = gray.shape
        minimum = max(1.5, min(h, w)*.025)
        ordered = sorted(detected,
                         key=lambda p: -np.linalg.norm(p[1]-p[0]))
        for points in ordered:
            a, b = points.astype(float)
            length = float(np.linalg.norm(b-a))
            if length < minimum:
                continue
            unit = (b-a)/length
            normal = np.array([-unit[1], unit[0]])
            # A crop edge may be the only detected segment along a viewport
            # boundary. It proves the outer raster cutoff, not native motif
            # geometry, and must not reject a complete model that preserves
            # the same crop. Pixel and regional gates still enforce the visible
            # frame and any foreground that is present.
            border_segment = any(
                max(abs(a[axis]-edge),abs(b[axis]-edge)) <= .75
                for axis,edge in (
                    (0,0.), (0,float(w-1)),
                    (1,0.), (1,float(h-1)),
                )
            )
            # Only numerical duplicates may merge. A two-pixel neighbourhood
            # can contain two genuinely distinct strokes in a tiny image.
            if any(abs(float(unit @ item['unit'])) > .995
                   and abs(float((a-item['points'][0]) @ item['normal'])) < .25
                   and abs(float(((a+b)/2-item['points'].mean(axis=0)) @ unit)) < .25
                   for item in self.lines):
                continue
            radius = min(max(1.,min(h,w)/8), max(3., min(10., length*.12)))
            along = np.linspace(.12, .88, max(8, min(128, int(length))))
            across = np.linspace(-radius, radius, 2*int(np.ceil(radius))+1)
            grid = a + along[:, None, None]*(b-a) + across[None, :, None]*normal
            valid = ((grid[..., 0]>=0)&(grid[..., 0]<=w-1)
                     &(grid[..., 1]>=0)&(grid[..., 1]<=h-1)).all(axis=1)
            grid = grid[valid]
            if len(grid) < 4:
                continue
            maps = (grid[..., 0].astype('float32'), grid[..., 1].astype('float32'))
            profile = _profile(source_pixels, maps)
            energy = float(np.mean(profile**2))
            # Compare measured signal energy to local sample-to-sample noise.
            noise = float(np.mean(np.diff(profile, axis=0)**2))/2
            if energy <= max(1., noise):
                continue
            centers = grid[:,len(across)//2,:]
            core = centers[:,None,:]+np.array([-.5,0.,.5])[None,:,None]*normal
            core_maps = (core[...,0].astype('float32'),core[...,1].astype('float32'))
            signature = _core_signature(source_pixels,core_maps)
            signature_energy = float(np.mean(signature**2))
            signature_noise = float(np.mean(np.diff(signature,axis=0)**2))/2
            core_pixels = cv2.remap(source_pixels,*core_maps,cv2.INTER_LINEAR)
            # Curvature distinguishes neighbouring stroke ridges, but a
            # monotone boundary has no ridge to preserve. Its second derivative
            # can change sign merely through antialiasing or a stronger edge.
            ridge = float(np.mean((core_pixels[:,1]-core_pixels[:,0])
                                  *(core_pixels[:,1]-core_pixels[:,2])))
            self.lines.append(dict(points=points, unit=unit, normal=normal,
                                   maps=maps, profile=profile, energy=energy,
                                   core_maps=core_maps,signature=signature,
                                   reliable_geometry=length>=3. and not border_segment,
                                   reliable_core=(signature_energy>max(1.,signature_noise)
                                                  # Ridge curvature must exceed the
                                                  # measured along-stroke noise too.
                                                  # A weak JPEG ripple beside a real
                                                  # edge is not a second sure core.
                                                  and ridge>max(1.,signature_noise))))
            if len(self.lines) >= 128:
                break
        self._prepare_measurements()

    def _prepare_measurements(self):
        offsets=np.array([(n,t) for n in (-1.,0.,1.) for t in (-1.,0.,1.)]+[(-.5,0.),(.5,0.)])
        self.offset_count=len(offsets)
        for line in self.lines:
            count=len(line['profile'])
            sections=np.array_split(np.arange(count),min(4,count//2))
            line['starts']=np.array([s[0] for s in sections])
            line['counts']=np.array([len(s) for s in sections])
            for key in ('profile','signature'):
                line[key+'_energy']=np.array([max(1.,float(np.mean(line[key][s]**2))) for s in sections])
            for key in ('maps','core_maps'):
                line[key+'_offsets']=tuple(np.asarray(
                    coordinate[None,:,:]+offsets[:,0,None,None]*line['normal'][axis]
                    +offsets[:,1,None,None]*line['unit'][axis],dtype='float32').reshape(-1,coordinate.shape[1])
                    for axis,coordinate in enumerate(line[key]))
            line['nearby']=any(other is not line and abs(float(other['unit']@line['unit']))>.98
                and abs(float((other['points'].mean(axis=0)-line['points'].mean(axis=0))@line['normal']))
                    < max(3.,np.linalg.norm(line['points'][1]-line['points'][0])*.12)
                and min(max(other['points']@line['unit']),max(line['points']@line['unit']))
                    > max(min(other['points']@line['unit']),min(line['points']@line['unit']))
                for other in self.lines)

    @staticmethod
    def _section_scores(actual,line,key):
        reference=line[key]
        # This gate measures lost source signal. Stronger matching ink is not
        # erasure: symmetric squared error wrongly rejected intact, sharper
        # contours. Extra paint remains subject to the independent pixel gates.
        missing=np.maximum(0.,np.abs(reference[None,...])-np.sign(reference[None,...])*actual)
        errors=np.mean(np.square(missing).reshape(len(actual),len(reference),-1),axis=2)
        sections=np.add.reduceat(errors,line['starts'],axis=1)/line['counts'][None,:]
        return np.max(sections/line[key+'_energy'][None,:],axis=1)

    def measure(self, image):
        pixels=np.asarray(image,dtype='float32')
        if pixels.shape[:2] != self.shape:
            raise ValueError('line_evidence_shape_mismatch')
        # Search and preview can request the exact same measurement in turn.
        # Keep one bounded result per immutable reference, never an identity of
        # a mutable array. Large rasters avoid the temporary hash byte copy.
        key = ((pixels.shape, hashlib.sha256(pixels.tobytes()).digest())
               if pixels.nbytes <= 4*1024*1024 else None)
        previous = getattr(self, '_last_measurement', None)
        if key is not None and previous is not None and previous[0] == key:
            return deepcopy(previous[1])
        raster_models=(pixels,cv2.GaussianBlur(pixels,(3,3),.5))
        losses=[]
        for line in self.lines:
            count=len(line['profile'])
            model_losses=[]
            for raster in raster_models:
                profiles=_profile(raster,line['maps_offsets']).reshape(self.offset_count,count,*line['profile'].shape[1:])
                loss=float(self._section_scores(profiles,line,'profile').min())
                if line['nearby'] and line['reliable_core']:
                    signatures=_core_signature(raster,line['core_maps_offsets']).reshape(self.offset_count,count,-1)
                    loss=max(loss,float(self._section_scores(signatures,line,'signature').min()))
                model_losses.append(loss)
            losses.append(min(model_losses))
        reliable=[value for line,value in zip(self.lines,losses) if line['reliable_geometry']]
        loss=.5*(float(np.mean(np.minimum(reliable,1.)))+min(1.,max(reliable))) if reliable else 0.
        result = dict(supported=bool(reliable),loss=loss,violation=max(0.,max(reliable,default=0.)-.5),
                    uncertain_segments=sum(not line['reliable_geometry'] for line in self.lines),
                    passed=all(value<=.5 for value in reliable),
                    lines=[dict(points=line['points'].tolist(),loss=value,reliable=line['reliable_geometry'])
                           for line,value in zip(self.lines,losses)])
        self._last_measurement = (key, deepcopy(result)) if key is not None else None
        return result


@lru_cache(maxsize=4)
def _cached(shape, pixels):
    return LineEvidence(np.frombuffer(pixels, dtype=np.uint8).reshape(shape))


def line_evidence(image):
    pixels = np.asarray(image, dtype=np.uint8)
    return _cached(pixels.shape, pixels.tobytes())


class UnresolvedTemplateLines:
    """Absence of raster detection does not authorize erasing template ink.

    Only unresolved native connectors retain their paint and relative width.
    Their position can still follow a shared pose. Detected connectors are
    fitted freely against source evidence, with no template-derived minima.
    """
    def __init__(self, reference, svg):
        self.height, self.width = reference.shape[:2]
        self.reference = line_evidence(reference)
        self.no_source_signal = bool(np.ptp(np.asarray(reference,dtype=float),axis=(0,1)).max() == 0)
        self.original = self._lines(svg)
        self.visibility_context = self._visibility_context(svg)
        self.unresolved = []
        for i, line in enumerate(self.original):
            points = line['points']
            delta = points[1]-points[0]
            length = np.linalg.norm(delta)
            if length <= 1e-12:
                continue
            unit = delta/length
            supported = any(item['reliable_geometry'] and abs(float(item['unit'] @ unit)) > .95
                            and abs(float((item['points'].mean(axis=0)-points.mean(axis=0))
                                          @ np.array([-unit[1],unit[0]]))) < max(2., length*.08)
                            and abs(float((item['points'].mean(axis=0)-points.mean(axis=0)) @ unit)) < length*.5
                            for item in self.reference.lines)
            if not supported:
                self.unresolved.append(i)

    def _lines(self, svg):
        from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
        try:
            from src.imageConverterTemplateTopology import _segments, _point_inside, _opaque_fill
            shapes = native_scene_geometry(svg, viewport=(self.width,self.height),
                        ignore_canvas_background=False, split_open_paths=True, include_canvas_background=True)
            motif = native_scene_geometry(svg,viewport=(self.width,self.height),split_open_paths=True)
            vertices = [np.asarray(_segments(s)).reshape(-1,2) for s in motif if 'text' not in s['kinds']]
            # Canvas paint stays fixed while the motif is aligned. Its scale
            # must not make a preserved connector appear to shrink. A radius
            # about the vertex centroid also remains invariant under rotation.
            points = np.concatenate(vertices) if vertices else np.zeros((1,2))
            span = 2*float(np.linalg.norm(points-points.mean(axis=0),axis=1).max())
            result = []
            for i,s in enumerate(shapes):
                if 'line' not in s['kinds'] or len(s.get('points',[])) != 2:
                    continue
                points = s['points'][0]+np.linspace(.15,.85,5)[:,None]*(s['points'][1]-s['points'][0])
                covered = []
                backing = []
                for point in points:
                    transmission = 1.
                    for other in shapes[i+1:]:
                        if (other.get('paint',{}).get('fill','none').casefold() not in {'none','transparent'}
                                and 'line' not in other['kinds'] and 'text' not in other['kinds']
                                and other.get('paint_visible',True)
                                and _point_inside(point,np.asarray(_segments(other)))):
                            transmission *= 1-min(1.,max(0.,other.get('fill_opacity',1.)))
                    covered.append(transmission)
                    color = '#ffffff'
                    for other in shapes[:i]:
                        if (_opaque_fill(other) and 'line' not in other['kinds'] and 'text' not in other['kinds']
                                and _point_inside(point,np.asarray(_segments(other)))):
                            color = other['paint']['fill']
                    backing.append(color)
                s['_line_context'] = (covered,backing,bool(s.get('paint_visible',True)),
                    bool(((points[:,0]>=0)&(points[:,0]<self.width)&(points[:,1]>=0)&(points[:,1]<self.height)).any()),
                    np.linalg.norm(s['points'][1]-s['points'][0])/max(span,1e-12))
                result.append(s)
            return result
        except (ValueError, TypeError, KeyError):
            return []

    @staticmethod
    def _visibility_context(svg):
        from xml.etree import ElementTree as ET
        from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
        root = ET.fromstring(inline_simple_svg_styles(svg))
        keys = {'clip-path','mask','filter','display','visibility','stroke-dasharray','stroke-dashoffset'}
        return tuple((node.tag,tuple(sorted((k,v) for k,v in node.attrib.items() if k in keys)),
                      ET.tostring(node,encoding='unicode') if node.tag.rsplit('}',1)[-1] in {'clipPath','mask','filter'} else '')
                     for node in root.iter() if keys.intersection(node.attrib)
                     or node.tag.rsplit('}',1)[-1] in {'clipPath','mask','filter'})

    @staticmethod
    def _ink(line):
        from PIL import ImageColor
        paint = line.get('paint', {})
        stroke = paint.get('stroke', 'none')
        try:
            stroke = ImageColor.getrgb(stroke)
        except ValueError:
            pass
        length = np.linalg.norm(line['points'][1]-line['points'][0])
        width = np.sqrt(max(0., np.linalg.eigvalsh(line['stroke_tensor']).min()))
        return stroke, line.get('stroke_opacity', 1.), width/max(length, 1e-12)

    def error(self, svg):
        if not self.unresolved:
            return ''
        if self._visibility_context(svg) != self.visibility_context:
            return 'unresolved_template_line_visibility_changed'
        candidates = self._lines(svg)
        # Injective matching: a single preserved line cannot stand for two.
        choices = {}
        for i in self.unresolved:
            stroke, opacity, width = self._ink(self.original[i])
            choices[i] = []
            for j, line in enumerate(candidates):
                color, alpha, ratio = self._ink(line)
                old_context = self.original[i]['_line_context']
                context = line['_line_context']
                # Attribute preservation alone does not preserve visible ink.
                # Keep coverage/backing and relative scene size when unresolved.
                if (color == stroke and np.isclose(alpha, opacity) and np.isclose(ratio, width)
                        and context[:4] == old_context[:4] and np.isclose(context[4],old_context[4])
                        and (not self.no_source_signal or np.isclose(
                            np.linalg.norm(line['points'][1]-line['points'][0]),
                            np.linalg.norm(self.original[i]['points'][1]-self.original[i]['points'][0])))):
                    choices[i].append(j)
        owners = {}
        def match(i, seen):
            for j in choices[i]:
                if j in seen:
                    continue
                seen.add(j)
                # Two distinct uncertain strokes cannot be collapsed onto one
                # visible location by retaining two coincident SVG elements.
                def same_location(a,b):
                    return (np.allclose(a['points'],b['points'],atol=1e-5)
                            or np.allclose(a['points'],b['points'][::-1],atol=1e-5))
                if any(k != j and same_location(candidates[j],candidates[k])
                       and not same_location(self.original[i],self.original[owner])
                       for k,owner in owners.items()):
                    continue
                if j not in owners or match(owners[j], seen):
                    owners[j] = i
                    return True
            return False
        if not all(match(i,set()) for i in sorted(choices,key=lambda i:len(choices[i]))):
            return 'unresolved_template_line_changed'
        assigned = list(owners.items())
        for n,(j,i) in enumerate(assigned):
            for k,other in assigned[:n]:
                def coincident(a,b):
                    return (np.allclose(a['points'],b['points'],atol=1e-5)
                            or np.allclose(a['points'],b['points'][::-1],atol=1e-5))
                if coincident(candidates[j],candidates[k]) and not coincident(self.original[i],self.original[other]):
                    return 'unresolved_template_lines_collapsed'
        return ''


def fit_native_lines(svg, consider, *, deadline, session):
    """Refine each native line's endpoints and paint against the shared loss."""
    import time
    from xml.etree import ElementTree as ET
    from src.imageConverterSample import adjusted
    root = ET.fromstring(svg)
    lines = [node for node in root.iter() if node.tag.rsplit('}', 1)[-1] == 'line']
    if not lines:
        return
    best = consider(svg)
    for step in (2., 1., .5, .25):
        for line in lines:
            for attribute in ('x1', 'y1', 'x2', 'y2', 'stroke-width', 'stroke'):
                original = line.get(attribute, '1' if attribute == 'stroke-width' else '0')
                if attribute == 'stroke':
                    from PIL import ImageColor
                    try:
                        rgb = ImageColor.getrgb(original)
                        if len(rgb) != 3:
                            continue
                        original = '#%02x%02x%02x' % rgb
                    except ValueError:
                        continue
                for sign in (-1, 1):
                    if time.monotonic() >= deadline or session.reason():
                        return
                    if attribute == 'stroke':
                        value = original
                        for channel in range(3):
                            value = adjusted(value, 'color', channel, sign*step*8, attribute)
                    else:
                        value = adjusted(original, 'scalar', 0, sign*step, attribute)
                    line.set(attribute, value)
                    loss = consider(ET.tostring(root, encoding='unicode'))
                    if loss is not None and loss < best-1e-12:
                        best, original = loss, value
                    else:
                        line.set(attribute, original)
