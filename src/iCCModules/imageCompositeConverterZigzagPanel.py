"""Fit a horizontal gradient panel, repeated zigzag and open inner frame."""
from __future__ import annotations
from src.iCCModules.imageCompositeConverterNativeRegistration import native_renderer, register_native, description_supported

import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search, pixel_quality


def repeated_panel_contract(description):
    text = str(description or '').casefold()
    return all(word in text for word in ('rahm', 'horizontal', 'verlauf', 'balken',
                                         'queranschl', 'liniengruppe', 'ungefüllt', 'je eine'))


def validate_repeated_line_panel(svg):
    """Prove a bounded repeated native group before counting its owned strokes."""
    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterRepresentation import drawing_nodes, path_points
    root = ET.fromstring(svg)
    nodes = list(drawing_nodes(root))
    rectangles = [node for _,node in nodes if node.tag.rsplit('}',1)[-1] == 'rect']
    paths = [(location,node) for location,node in nodes if node.tag.rsplit('}',1)[-1] == 'path']

    def require(condition):
        if not condition:
            raise ValueError('invalid_repeated_line_panel')

    require(len(rectangles) == 3 and len(nodes) == 3+len(paths)
            and len(paths) % 4 == 0 and 2 <= len(paths)//4 <= 16
            and not any(node.get('transform') for node in root.iter()))
    outer = [node for node in rectangles if node.get('fill','').startswith('url(')]
    inner = [node for node in rectangles if node.get('fill') == 'none']
    require(len(outer) == len(inner) == 1)
    outer,inner = outer[0],inner[0]
    rail = next(node for node in rectangles if node is not outer and node is not inner)
    box = lambda node: np.array([float(node.get(k,0)) for k in ('x','y','width','height')])
    ox,oy,ow,oh = box(outer)
    ix,iy,iw,ih = box(inner)
    rx,ry,rw,rh = box(rail)
    require(np.isfinite(np.r_[box(outer),box(inner),box(rail)]).all()
            and min(ow,oh,iw,ih,rw,rh) > 0 and oh > ow
            and ox < ix < ix+iw < ox+ow and oy < iy < iy+ih < oy+oh
            and ox-1 <= rx < rx+rw < ix and oh*.6 < rh <= oh+2)
    segments = []
    for location,node in paths:
        line = path_points(node)
        require(len(line) == 1 and not line[0][1] and len(line[0][0]) == 2)
        inherited = dict(root.attrib)
        parent = root
        for index in location:
            parent = parent[index]
            inherited.update(parent.attrib)
        require(inherited.get('stroke','none') != 'none'
                and float(inherited.get('stroke-width',0)) > 0
                and float(inherited.get('opacity',1)) > 0
                and float(inherited.get('stroke-opacity',1)) > 0)
        segments.append(line[0][0])
    groups = np.array(segments).reshape(-1,4,2,2)
    centers = groups[:,1,0,1]
    require(np.isfinite(groups).all() and np.all(np.diff(centers) > 0))
    tolerance = 2e-4
    require(centers[0] >= oy-tolerance and centers[-1] <= oy+oh+tolerance)
    close = lambda a,b: bool(np.max(abs(np.asarray(a)-np.asarray(b))) <= tolerance)
    if len(centers) > 2:
        require(close(np.diff(centers), np.repeat(np.diff(centers)[0],len(centers)-1)))
    for group,cy in zip(groups,centers):
        upper,middle,lower,connection = group
        ax,bx = upper[:,0]
        require(rx+rw < ax < bx < ix and close(middle[0,0],ax)
                and bx <= middle[1,0] < ix and close(lower[:,0],upper[:,0])
                and close(middle[:,1],[cy,cy]) and upper[1,1] < upper[0,1] < cy
                and close(lower[:,1],2*cy-upper[:,1])
                and close(connection[:,1],[cy,cy])
                and connection[0,0] <= rx+1 and rx+rw <= connection[1,0] < ax)
        require(close(group-groups[0], np.tile([0,cy-centers[0]],(4,2,1))))
    return len(paths)


def fit_zigzag_panel(width, height, *, description, image, render_fn, error_fn):
    render_fn = native_renderer(render_fn, image)
    text = str(description or '').casefold()
    repeated = 'liniengruppe' in text and 'balken' in text
    if not all(t in text for t in ('rechteck', 'rahm', 'horizontal', 'verlauf', 'link', 'recht', 'ungefüllt')):
        return None
    if not repeated and 'zickzack' not in text:
        return None
    if any(t in text for t in ('kreis', 'andreaskreuz', 'diagonal', 'griff', 'zusätzlich', 'vertikaler verlauf')):
        return None
    description_supported()
    arr = np.asarray(image)
    if arr.shape != (height, width, 3) or min(width, height) < 16:
        return None
    pixels = arr.astype(float)
    ys, xs = np.nonzero(np.min(arr, axis=2) < 240)
    if len(xs) < 50:
        return None
    x, y, w, h = cv2.boundingRect(np.column_stack((xs, ys)).astype(np.int32))
    independent_mark_extent = False
    mark_extent = None
    if not repeated:
        # The left stroke may visibly continue beyond the frame into the
        # viewport crop. Observe the frame from its right half independently;
        # an extra stroke row must not stretch the rectangular housing.
        frame_rows = np.flatnonzero((np.min(arr[:, x+w//2:x+w], axis=2) < 240).any(axis=1))
        if len(frame_rows) and (frame_rows[0] > y or frame_rows[-1]+1 < y+h):
            mark_extent = (float(y), float(y+h))
            y, h = int(frame_rows[0]), int(frame_rows[-1]-frame_rows[0]+1)
            independent_mark_extent = True
    if h <= w or min(w, h) < 16:
        return None
    profile = np.median(pixels[y+2:y+h-2, x:x+w], axis=0)
    gray = profile.mean(axis=1)
    smooth = cv2.GaussianBlur(gray[:, None], (1, 0), max(2, w*.06)).ravel()
    # A translated crop can leave the inner frame one column from the edge.
    # Its two neighbours still provide an independent trough observation.
    candidates = [i for i in range(3, w-2) if gray[i] <= min(gray[i-1], gray[i+1])
               and gray[i] < max(gray[i-1], gray[i+1])
               and gray[i]-smooth[i] < -8 and i > w*.3]
    groups = []
    for i in candidates:
        if groups and i-groups[-1][-1] <= 2:
            groups[-1].append(i)
        else:
            groups.append([i])
    troughs = [int(round(np.mean(group))) for group in groups]
    if repeated and len(troughs) == 1:
        # Retry only a missing second edge. Otherwise the adjacent outer rim
        # must not displace an independently observed pair of inner sides.
        for edge in (w-3,w-2):
            if (edge > troughs[0]+w*.2
                    and gray[edge] <= min(gray[edge-1],gray[edge+1])
                    and max(gray[edge-1],gray[edge+1])-gray[edge] >= 8
                    and gray[edge]-smooth[edge] < -5):
                troughs.append(edge)
                break
    if len(troughs) != 2:
        return None
    left, right = troughs
    if not w*.3 < left < right < w-1 or right-left < w*.2:
        return None
    # The vertical edges are removed before estimating the underlying fill.
    clean = profile.copy()
    for edge in troughs:
        lo, hi = max(0, edge-1), min(w-1, edge+1)
        clean[lo:hi+1] = np.linspace(profile[lo], profile[hi], hi-lo+1)
    # Repeated deviations from the column fill supply both period and phase;
    # neither is copied from a catalog or inferred from the image filename.
    rail_columns = np.flatnonzero(gray[:left//2] < gray.max()-60)
    if repeated and (len(rail_columns) < 2 or np.any(np.diff(rail_columns) != 1)):
        return None
    if repeated:
        first_fill = int(rail_columns[-1])+2
        slope = profile[first_fill+1]-profile[first_fill]
        for i in range(first_fill):
            clean[i] = profile[first_fill]+(i-first_fill)*slope
    indices = np.unique(np.rint(np.linspace(0 if repeated else 2, w-3, min(9, w-4))).astype(int))
    shades = clean[indices]
    start = x+int(rail_columns[-1])+2 if repeated else x+3
    end = x+left-2
    if end-start < 3:
        return None
    deviation = np.maximum(0, (profile[start-x:end-x][None, :, :]-pixels[y+2:y+h-2, start:end]).mean(axis=2))
    if not repeated:
        active = np.flatnonzero((deviation > 12).sum(axis=0) > h*.04)
        if len(active) < 3:
            return None
        deviation = deviation[:, active[0]:active[-1]+1]
        end = start+int(active[-1])+1
        start += int(active[0])
    signature = (deviation if repeated else deviation[:, :max(1, (end-start)//3)]).sum(axis=1)
    signature -= signature.mean()
    if np.std(signature) < 4:
        return None
    correlations = [(float(np.sum(signature[:-lag]*signature[lag:]) /
                           max(1e-9, np.linalg.norm(signature[:-lag])*np.linalg.norm(signature[lag:]))), lag)
                    for lag in range(4, max(5, h//3))]
    peaks = [(score, lag) for score, lag in correlations if score > (.35 if repeated else .5)
             and all(score >= other for other, l in correlations if abs(l-lag) == 1)]
    if repeated:
        turns = [i for i in range(1, len(signature)-1) if signature[i] > signature.max()*.4
                 and signature[i] >= max(signature[i-1], signature[i+1])]
        centers = []
        for i in turns:
            if centers and i-centers[-1][-1] <= 1:
                centers[-1].append(i)
            else:
                centers.append([i])
        centers = np.array([np.mean(group) for group in centers])
        if len(centers) < 3:
            return None
        spacing = float(np.median(np.diff(centers)))
        lattice = np.rint((centers-centers[0])/spacing)
        period, origin = np.polyfit(lattice, centers, 1)
        if not 4 < period < h/3 or np.max(np.abs(centers-(origin+lattice*period))) > period*.15:
            # Clipping or antialiasing can hide a repetition peak. A doubled
            # gap must not shift the period to the median of two spacings.
            spacing = float(np.min(np.diff(centers)))
            lattice = np.rint((centers-centers[0])/spacing)
            period, origin = np.polyfit(lattice, centers, 1)
        if not 4 < period < h/3 or np.max(np.abs(centers-(origin+lattice*period))) > period*.15:
            return None
        phase = float(y+2+origin)
    else:
        if not peaks:
            return None
        period = float(min(peaks, key=lambda item: item[1])[1])
    # A folded spatial signature locates the left-hand zigzag turns.
    weights = (deviation if repeated else deviation[:, :max(1, (end-start)//3)]).sum(axis=1)
    folded = np.array([weights[np.arange(len(weights)) % int(period) == i].mean() for i in range(int(period))])
    if not repeated:
        phase = float(y+2+np.argmax(folded))
    lx, rx = float(start-.5), float(end-.5)
    # Horizontal frame edges are visible in the right rectangle's row profile.
    row = pixels[y:y+h, x+left+2:x+right-1].mean(axis=(1, 2))
    top = y+int(np.argmin(row[1:max(3, h//5)]))+1
    bottom = y+h-max(3, h//5)+int(np.argmin(row[-max(3, h//5):-1]))
    if independent_mark_extent or repeated:
        # Keep the brighter inner frame distinct from a dark outer crop edge.
        margin = max(3, int(round(min(w,h)*.06)))
        top = y+margin+int(np.argmin(row[margin:max(margin+1,h//5)]))
        lo, hi = h-max(3,h//5), h-margin
        bottom = y+lo+int(np.argmin(row[lo:max(lo+1,hi)]))
    rim_pixels = np.concatenate((pixels[y, x:x+w], pixels[y+h-1, x:x+w]))
    # A cropped repeated frame can leave pale antialiasing across half the
    # border. Its darker observed quartile still measures the actual rim ink.
    rim = np.percentile(rim_pixels, 25, axis=0) if repeated else np.median(rim_pixels, axis=0)
    inner = (profile[left]+profile[right])/2
    mark = np.median(pixels[y+2:y+h-2, start:end][deviation > np.percentile(deviation, 85)], axis=0)
    # Outer frame; inner frame; zigzag; three observed stroke colors; fill shift.
    p = [x+.5, y+.5, w-1., h-1., 1., x+left+.5, top+.5, right-left, bottom-top, 1.,
         lx, rx, period, phase, .7, *rim, *inner, *mark, 0., 0., 0.]
    if repeated:
        my, mx = np.nonzero(deviation > max(25, np.percentile(deviation, 85)))
        if len(mx) < 10:
            return None
        p[10:12] = [float(start+mx.min()+.5), float(start+mx.max()+.5)]
        rail_x = x+float(rail_columns[0])
        rail_width = float(rail_columns[-1]-rail_columns[0]+1)
        rail_mask = pixels[:, int(rail_x+rail_width/2)].mean(axis=1) < gray.max()-60
        observed_y = np.flatnonzero(rail_mask)
        p.extend([rail_x, float(observed_y.min()), rail_width, float(observed_y.max()-observed_y.min()+1),
                  period*.12, period*.4, 0., float(start)-rail_x-rail_width,
                  *np.median(pixels[observed_y, int(rail_x+rail_width/2)], axis=0)])
    elif independent_mark_extent:
        p.extend(mark_extent)

    def color(v):
        return '#' + ''.join(f'{int(round(c)):02x}' for c in np.clip(v[::-1], 0, 255))

    def points(v):
        ax, bx, cycle, origin = v[10:14]
        low, high = v[1], v[1]+v[3]
        if independent_mark_extent:
            low, high = v[27:29]
        first = int(np.floor((low-origin)/(cycle/2)))+1
        last = int(np.ceil((high-origin)/(cycle/2)))
        def at(t):
            f = ((t-origin)/cycle) % 1
            return ax+(bx-ax)*(1-abs(2*f-1))
        return [(at(low), low)] + [(ax if k % 2 == 0 else bx, origin+k*cycle/2)
                                   for k in range(first, last)] + [(at(high), high)]

    def valid(v):
        ox, oy, ow, oh, bw, ix, iy, iw, ih, sw = v[:10]
        ax, bx, cycle, _, zw = v[10:15]
        return (np.isfinite(v).all() and min(ow, oh, iw, ih) > 3 and oh > ow
                and (not independent_mark_extent or 0 <= v[27] < v[28] <= height)
                and ox < ax < bx < ix < ix+iw < ox+ow and oy < iy < iy+ih < oy+oh
                and 4 <= cycle <= oh/3 and .1 <= min(bw, sw, zw) and max(bw, sw, zw) < ow*.2
                and (not repeated or (ox-1 <= v[27] < v[27]+v[29] < ax and v[29] > .2
                     and oh*.6 < v[30] <= oh+2 and 0 < v[31] < v[32] < cycle/2
                     and 0 <= v[33] < ix-bx and 0 <= v[34] < ax-v[27]-v[29])))

    dash_styles = ['', '', '']  # Outer frame, inner frame and repeated strokes.
    profile_space = False

    def svg(v):
        ox, oy, ow, oh, bw, ix, iy, iw, ih, sw = v[:10]
        stops = ''.join(f'<stop offset="{(i+.5)/w:.6f}" stop-color="{color(shade+v[24:27])}"/>'
                        for i, shade in zip(indices, shades))
        gradient_coordinates = (f'gradientUnits="userSpaceOnUse" x1="{x}" y1="0" x2="{x+w}" y2="0"'
                                if profile_space else 'x1="0" y1="0" x2="1" y2="0"')
        coords = ' '.join(f'{a:.6f},{b:.6f}' for a,b in points(v))
        if repeated:
            ax, bx, cycle, origin, zw = v[10:15]
            rail_x, rail_y, rail_w, rail_h, gap, rise, extension, connection = v[27:35]
            mark_svg = (f'<rect x="{rail_x:.6f}" y="{rail_y:.6f}" width="{rail_w:.6f}" height="{rail_h:.6f}" fill="{color(v[35:38])}"/>'
                        f'<g stroke="{color(v[21:24])}" stroke-width="{zw:.6f}"{dash_styles[2]}>')
            for k in range(int(np.ceil((oy-origin)/cycle)), int(np.floor((oy+oh-origin)/cycle))+1):
                cy = origin+k*cycle
                for a,b,c,d in [(ax,cy-gap,bx,cy-rise), (ax,cy,bx+extension,cy),
                                (ax,cy+gap,bx,cy+rise)]:
                    mark_svg += f'<path d="M {a:.6f} {b:.6f} L {c:.6f} {d:.6f}"/>'
                # The rail's short connections are solid, independently of
                # the repeated group's dashed strokes and their fitted ink.
                mark_svg += (f'<path d="M {ox:.6f} {cy:.6f} L {rail_x+rail_w+connection:.6f} {cy:.6f}"'
                             f' stroke="{color(v[35:38])}" stroke-dasharray="none"/>')
            mark_svg += '</g>'
        else:
            mark_svg = f'<polyline points="{coords}" fill="none" stroke="{color(v[21:24])}" stroke-width="{v[14]:.6f}"/>'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
                f'<defs><linearGradient id="panel_fill" {gradient_coordinates}>{stops}</linearGradient></defs>'
                f'<rect x="{ox:.6f}" y="{oy:.6f}" width="{ow:.6f}" height="{oh:.6f}" fill="url(#panel_fill)" stroke="{color(v[15:18])}" stroke-width="{bw:.6f}"{dash_styles[0]}/>'
                f'<rect x="{ix:.6f}" y="{iy:.6f}" width="{iw:.6f}" height="{ih:.6f}" fill="none" stroke="{color(v[18:21])}" stroke-width="{sw:.6f}"{dash_styles[1]}/>'
                f'{mark_svg}</svg>\n')

    evaluations = 0
    session = current_search()
    render_cache = {}
    border = np.concatenate((pixels[0], pixels[-1], pixels[:, 0], pixels[:, -1]))
    observed_crop = bool(repeated and session and np.any(np.max(abs(border-255.),axis=1)>5))
    background = np.median(border, axis=0)
    reference_contrast = np.max(np.abs(pixels-background), axis=2) > 25
    collect_satisfactory = bool((repeated or independent_mark_extent) and session and session.is_reference(arr))
    repair_objective = False
    satisfactory = None
    certified_satisfactory = False
    initial_error = None
    neutral = bool(repeated and np.array_equal(arr[:,:,0],arr[:,:,1])
                   and np.array_equal(arr[:,:,1],arr[:,:,2]))
    color_starts = {15,18,21,24,35}
    color_followers = {index+offset for index in color_starts for offset in (1,2)}
    coordinates = [index for index in range(len(p)) if not neutral or index not in color_followers]

    def perturb(values,index,delta):
        candidate=values.copy()
        if neutral and index in color_starts:
            candidate[index:index+3]=[value+delta for value in values[index:index+3]]
        else:
            candidate[index]+=delta
        return candidate

    def retain_satisfactory(v, result, quality=None):
        nonlocal satisfactory,certified_satisfactory
        if collect_satisfactory:
            quality = quality if quality is not None else pixel_quality(arr, result[2])
            if quality and quality['passed'] and (satisfactory is None or result[0] < satisfactory[1][0]):
                satisfactory = v.copy(), result
                if (session and initial_error is not None and result[3]<initial_error-1e-9
                        and (np.max(abs(pixels-result[2].astype(float)),axis=2)>65).mean()<=.04):
                    from src.iCCModules.imageCompositeConverterDescriptionLanguage import DescriptionRejected
                    from src.iCCModules.imageCompositeConverterSearchPortfolio import validated_result
                    try:
                        certified_satisfactory = validated_result(dict(svg=result[1],rendered=result[2],error=result[3],
                            source='raster_repeated_line_panel_v1' if repeated else 'raster_zigzag_panel_v1',
                            parameters=np.asarray(v).tolist()),arr)
                    except DescriptionRejected:
                        pass  # Keep searching; unproved geometry is never published.
        return result

    def measure(v):
        nonlocal evaluations
        if certified_satisfactory or not valid(v):
            return None
        if session and session.time_reason():
            return None
        content = svg(v)
        if observed_crop:
            from src.iCCModules.imageCompositeConverterCanvas import observed_viewport_crop
            content = observed_viewport_crop(content,width,height)
        if content in render_cache:
            return retain_satisfactory(v, render_cache[content])
        evaluations += 1
        if session:
            session.evaluations += 1
        raster = render_fn(content, width, height)
        if raster is None:
            return None
        if (np.max(np.abs(pixels-raster.astype(float)), axis=2) > 65).mean() > .04 and repair_objective:
            return None
        error = float(error_fn(image, raster))
        if not np.isfinite(error):
            return None
        score = float(np.square(pixels-raster.astype(float)).mean())
        # A low whole-image MSE can erase a pale frame or a short zigzag leg.
        # Use the observed foreground in both repeated and continuous motifs.
        contrast = np.max(np.abs(raster.astype(float)-background), axis=2) > 25
        score += 1000*float((contrast != reference_contrast).mean())
        quality = pixel_quality(arr,raster) if repair_objective or collect_satisfactory else None
        if repair_objective:
            score += 10000*(.1*(1-quality['foreground_iou'])+.2*(1-quality['edge_alignment']))
        result = score, content, raster, error
        if len(render_cache) >= 1024:
            render_cache.clear()
        render_cache[content] = result
        return retain_satisfactory(v, result, quality)

    best = measure(p)
    if best is None:
        return None
    initial_error = best[3]
    if independent_mark_extent:
        # Regress the two alternating line extents and phase from contrast
        # centroids. These are a small native triangle-wave model, never traced
        # contour vertices. The real renderer decides whether the seed helps.
        observed_rows, observed_x, weights = [], [], []
        for index, signal in enumerate(deviation):
            ink = np.maximum(0., signal-8.)
            if ink.sum() > 12:
                observed_rows.append(y+2+index+.5)
                observed_x.append(float(np.average(np.arange(len(ink))+start+.5,weights=ink)))
                weights.append(float(ink.sum()))
        if len(observed_rows) >= 8:
            rows_native = np.asarray(observed_rows)
            x_native = np.asarray(observed_x)
            weights_native = np.sqrt(np.asarray(weights))
            models = []
            for origin in np.linspace(y+2,y+2+period,49):
                fraction = ((rows_native-origin)/period)%1
                triangle = 1-abs(2*fraction-1)
                design = np.column_stack((1-triangle,triangle))
                edges = np.linalg.lstsq(design*weights_native[:,None],x_native*weights_native,rcond=None)[0]
                score = float(np.mean((design@edges-x_native)**2))
                models.append((score,origin,edges))
            native_seed = p.copy()
            for _, origin, edges in sorted(models,key=lambda item:item[0])[:3]:
                candidate = native_seed.copy()
                candidate[:4] = (np.asarray(candidate[:4])+[.5,.5,-1.,-1.]).tolist()
                candidate[10:14] = [*edges,period,origin]
                candidate[15:18] = np.clip(2*rim-255,0,255)
                candidate[18:21] = np.clip(2*inner-(clean[left]+clean[right])/2,0,255)
                candidate[21:24] = np.clip(2*mark-np.median(clean,axis=0),0,255)
                if valid(candidate):
                    measured = measure(candidate)
                    if measured is not None and measured[0] < best[0]-1e-9:
                        p,best=candidate,measured

    def diagnose(stage):
        import os
        if session and os.environ.get('ICC_REPEATED_DIAGNOSTICS') == '1':
            predicted=np.max(abs(best[2].astype(float)-background),axis=2)>25
            session.record(event='repeated_panel_stage',stage=stage,evaluations=evaluations,
                quality=pixel_quality(arr,best[2]),parameters=np.asarray(p).tolist(),svg=best[1],
                background=background.tolist(),reference_columns=reference_contrast.sum(axis=0).tolist(),
                missing_columns=(reference_contrast & ~predicted).sum(axis=0).tolist(),
                extra_columns=(~reference_contrast & predicted).sum(axis=0).tolist())

    diagnose('initial')
    for step in (1., .5, .25, .125):
        # A repeated scene still needs palette and coupled stroke refinement.
        # Repeating every coarse coordinate consumes that shared deadline even
        # for a translated, white-bordered scene whose frame is not clipped.
        for _ in range(1 if repeated else 2):
            for index in coordinates:
                for sign in (-1, 1):
                    candidate = perturb(p,index,sign*step*(8 if 15 <= index < 27 or index >= 35 else 1))
                    result = measure(candidate)
                    if result is not None and result[0] < best[0]-1e-9:
                        p, best = candidate, result
    diagnose('coarse_registration')
    if certified_satisfactory:
        p,best=satisfactory
    if repeated and not certified_satisfactory:
        # Refine the bounded gradient palette independently of the strokes.
        # A dark rail cannot be allowed to stand in for the hidden panel fill.
        for step in (8., 4., 2., 1.):
            for index in range(len(shades)):
                for sign in (-1, 1):
                    old = shades[index].copy()
                    shades[index] = old+sign*step
                    result = measure(p)
                    if result is not None and result[0] < best[0]-1e-9:
                        best = result
                    else:
                        shades[index] = old
        diagnose('palette')
        if certified_satisfactory:
            p,best=satisfactory
        quality = pixel_quality(arr, best[2])
        if quality and not quality['passed'] and not certified_satisfactory:
            # The measured palette belongs to observed image columns. A
            # cropped frame may extend beyond them; changing its outline must
            # not stretch those already observed gradient coordinates too.
            profile_space = True
            repair_objective = True
            render_cache.clear()
            collect_satisfactory = True
            repair_seed = measure(p)
            if repair_seed is None:
                profile_space = False
                repair_seed = measure(p)
            if repair_seed is None:
                return None
            best = repair_seed
            diagnose('profile_space')
            # A darkened terminal stop can substitute for a displaced frame
            # edge while painting an extra full-height foreground column.
            # Compare the endpoint shade and right edge together; neither
            # isolated move has to improve that coupled registration first.
            incumbent=p.copy()
            palette=shades.copy()
            chosen_palette=palette.copy()
            for edge_delta in (-1.,-.5,0.,.5,1.):
                for shade_delta in (-8.,-4.,0.,4.,8.):
                    shades[:]=palette
                    shades[-1]=palette[-1]+shade_delta
                    candidate=incumbent.copy()
                    candidate[2]+=edge_delta
                    result=measure(candidate)
                    if result is not None and result[0]<best[0]-1e-9:
                        p,best=candidate,result
                        chosen_palette=shades.copy()
            shades[:]=chosen_palette
            diagnose('terminal_palette_and_frame')
            # The top/bottom raster fringe can make the first rim estimate
            # pale. Compare the independently observed rail ink at native
            # boundary alternatives before refining dashed interior strokes.
            incumbent = p.copy()
            for bounds in (incumbent[:4], [x+.5, y+.5, w-1., h-1.],
                           [x+1., y+1., w-2., h-2.]):
                for stroke_width in (.5, .75, 1., 1.25):
                    candidate = incumbent.copy()
                    candidate[:4] = bounds
                    candidate[4] = stroke_width
                    candidate[15:18] = incumbent[35:38]
                    result = measure(candidate)
                    if result is not None and result[0] < best[0]-1e-9:
                        p, best = candidate, result
            # A pale thin solid line can mimic the average energy of dashes.
            # Rank coarse widths/phases first, then refine the winning native
            # pattern. Keep the exhaustive grid for an unresolved scene below.
            dash_groups=((2,21,14),(1,18,9),(0,15,4))
            original_dash_widths={index:p[index] for _,_,index in dash_groups}
            def search_dashes(groups, *, coarse=True):
                nonlocal p,best
                all_factors=(.5,.75,1.,1.5,2.,3.)
                for group,ink_index,width_index in groups:
                    baseline=p.copy()
                    if not coarse:
                        baseline[width_index]=original_dash_widths[width_index]
                    chosen_style=dash_styles[group]
                    choice=None
                    def probe_dash(factor,on,off,phase):
                        nonlocal p,best,chosen_style,choice
                        candidate=baseline.copy()
                        candidate[width_index]*=factor
                        candidate[ink_index:ink_index+3]=baseline[35:38]
                        unit=candidate[width_index]
                        dash_styles[group]=(f' stroke-dasharray="{unit*on:.6f} {unit*off:.6f}"'
                                            f' stroke-dashoffset="{phase*unit*(on+off):.6f}"')
                        result=measure(candidate)
                        if result is not None and result[0]<best[0]-1e-9:
                            p,best,chosen_style=candidate,result,dash_styles[group]
                            choice=factor,on,off,phase
                    factors=all_factors
                    phases=(0.,.5) if coarse else (0.,.25,.5,.75)
                    for factor in factors:
                        for on,off in ((1.,1.),(3.,1.)):
                            for phase in phases:
                                probe_dash(factor,on,off,phase)
                    if coarse and choice is not None:
                        factor,on,off,phase=choice
                        for offset in ((phase-.25)%1,(phase+.25)%1):
                            probe_dash(factor,on,off,offset)
                    dash_styles[group]=chosen_style
            # Interior ink owns the observed repetitions. A solid outer frame
            # need not wait for every hypothetical dashed-frame variant.
            search_dashes(dash_groups[:2])
            diagnose('dash_hypotheses')
            for step in (2.,1.,.5):
                for index in range(len(shades)):
                    for sign in (-1,1):
                        old=shades[index].copy()
                        shades[index]=old+sign*step
                        result=measure(p)
                        if result is not None and result[0]<best[0]-1e-9:
                            best=result
                        else:
                            shades[index]=old
            search_dashes(dash_groups[2:])
            # Antialiasing admits a pale wide stroke and a dark thin stroke
            # with similar pixel energy. Single-coordinate refinement cannot
            # cross that valley. Compare coupled ink/width hypotheses against
            # the independently observed solid rail, retaining only improvements.
            fill_level = float(np.max(clean.mean(axis=1)))
            for ink_index, width_index in ((21, 14), (18, 9), (15, 4)):
                incumbent = np.array(p[ink_index:ink_index+3])
                observed = np.array(p[35:38])
                for fraction in (1., .75, .5):
                    candidate = p.copy()
                    ink = incumbent+fraction*(observed-incumbent)
                    candidate[ink_index:ink_index+3] = ink.tolist()
                    candidate[width_index] *= max(1., fill_level-incumbent.mean())/max(1., fill_level-ink.mean())
                    result = measure(candidate)
                    if result is not None and result[0] < best[0]-1e-9:
                        p, best = candidate, result
            # Thin frame edges can cross the foreground threshold within a
            # fraction of the old 1/8-pixel grid. Keep successful fits intact.
            for step in (.25, .125, .0625, .03125):
                for _ in range(2):
                    for index in coordinates:
                        for sign in (-1, 1):
                            candidate = perturb(p,index,sign*step*(8 if 15 <= index < 27 or index >= 35 else 1))
                            result = measure(candidate)
                            if result is not None and result[0] < best[0]-1e-9:
                                p, best = candidate, result
                diagnose('fine_registration:'+str(step))
            if satisfactory is None:
                # Period and phase move the whole observed repeated group.
                # Probe them jointly around the best registration instead of
                # requiring either isolated move to improve the loss first.
                for delta_period in (-.125, -.0625, 0., .0625, .125):
                    for delta_phase in (-.25, -.125, 0., .125, .25):
                        candidate = p.copy()
                        candidate[12] += delta_period
                        candidate[13] += delta_phase
                        measure(candidate)
            if satisfactory is None:
                search_dashes(dash_groups,coarse=False)
            if satisfactory is not None:
                p, best = satisfactory
    # Existing model-specific perturbations retain achromatic channel coupling.
    # Register only their independent coordinates; no donor/element changes.
    native_base = np.asarray(p, dtype=float).copy()

    def native_measure(v):
        trial = native_base.copy()
        for index, value in zip(coordinates, v):
            trial = perturb(trial, index, value-trial[index])
        return measure(trial)

    native_names = ('outer_x', 'outer_y', 'outer_width', 'outer_height', 'outer_stroke',
        'inner_x', 'inner_y', 'inner_width', 'inner_height', 'inner_stroke', 'zigzag_left', 'zigzag_right',
        'period', 'phase', 'zigzag_stroke', *(f'{role}_{c}' for role in ('outer', 'inner', 'mark', 'fill_shift') for c in 'bgr'),
        'rail_x', 'rail_y', 'rail_width', 'rail_height', 'dash', 'gap', 'dash_phase', 'rail_gap',
        'rail_b', 'rail_g', 'rail_r')
    if independent_mark_extent:
        native_names = native_names[:27]+('zigzag_top', 'zigzag_bottom')
    independent, best, adapter = register_native(native_base[coordinates], best, native_measure,
        image=arr, source='zigzag_panel', names=tuple(native_names[i] for i in coordinates),
        steps=[8. if 15 <= i < 27 or i >= 35 else 1. for i in coordinates])
    for index, value in zip(coordinates, independent):
        p = perturb(p, index, value-p[index])
    if best[3] >= initial_error-1e-9:
        return None
    if (np.max(np.abs(pixels-best[2].astype(float)), axis=2) > 65).mean() > .04:
        return None
    return {'svg': best[1], 'rendered': best[2], 'error': best[3], 'initial_error': initial_error,
            'parameters': p, 'evaluations': evaluations,
            'source': 'raster_repeated_line_panel_v1' if repeated else 'raster_zigzag_panel_v1',
            'search_adapter': adapter}
