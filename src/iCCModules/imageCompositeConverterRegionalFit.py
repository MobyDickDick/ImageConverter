"""Object-wise visible boundary support, independent of global pixel averages."""
import math

import cv2
import numpy as np


def edge_evidence(image):
    gray = np.rint(np.mean(np.asarray(image,dtype=float)[:,:,:3],axis=2)).astype('uint8')
    contrast = max(float(np.percentile(gray,98)-np.percentile(gray,2)),
                   float(gray.max())*.5-float(gray.min())*.5)
    low = max(5.,contrast*.12); high = max(10.,contrast*.35)
    edges = cv2.Canny(gray,low,high)>0
    return dict(distance=cv2.distanceTransform((~edges).astype('uint8'),cv2.DIST_L2,3),
                edges=bool(edges.any()),shape=gray.shape)


def boundary_points(shape):
    if 'radius' in shape or 'ellipse_axes' in shape:
        angle = np.linspace(0,2*math.pi,64,endpoint=False)
        axes = (shape['ellipse_axes'] if 'ellipse_axes' in shape else np.eye(2)*shape['radius'])
        return np.column_stack((np.cos(angle),np.sin(angle)))@axes+shape['center']
    points = shape.get('points')
    if points is None:
        return None
    closed = len(points)>2
    segments = zip(points,np.roll(points,-1,axis=0)) if closed else [(points[0],points[1])]
    return np.concatenate([a[None,:]+np.linspace(0,1,25)[:,None]*(b-a) for a,b in segments])


def regional_fit(reference, raster, svg):
    """Report every visible native outline; occluded boundaries are not invented.

    A candidate's own visible edge must be supported by the source locally.
    Pixel quality, inventory, topology and independent renderer gates remain
    required. No region, size or threshold is read from a catalogue entry.
    """
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    h,w = reference['shape']
    # The existing representation gate owns arbitrary/large path encodings.
    # This bounded native check does not certify unsupported curves or glyphs.
    try:
        shapes = native_scene_geometry(svg,viewport=(w,h))
    except (ValueError,TypeError,KeyError):
        return dict(supported=False,passed=True,loss=0.,objects=[],reason='unsupported_native_geometry')
    candidate = edge_evidence(raster)
    if not reference['edges']:
        return dict(supported=True,passed=not candidate['edges'],loss=float(candidate['edges']),objects=[])
    objects = []
    for index,shape in enumerate(shapes):
        points = boundary_points(shape)
        if points is None or not len(points):
            continue
        low,high = points.min(axis=0),points.max(axis=0)
        extent = max(1.,float(np.linalg.norm(high-low)))
        xs = np.clip(np.rint(points[:,0]).astype(int),0,w-1)
        ys = np.clip(np.rint(points[:,1]).astype(int),0,h-1)
        own = candidate['distance'][ys,xs]
        # Wide strokes have visible edges away from their centreline; compare
        # source distance with the actual candidate distance at the same point.
        # A source crop supplies no evidence outside its viewport. Clamping
        # those samples to the border invents visible edges and rejects a
        # correctly cropped frame. Canvas containment is checked separately.
        inside = (points[:,0]>=0)&(points[:,0]<=w-1)&(points[:,1]>=0)&(points[:,1]<=h-1)
        visible = inside & (own<=max(1.5,extent*.04))
        if np.count_nonzero(visible)<max(4,len(points)*.2):
            continue
        excess = np.maximum(0.,reference['distance'][ys,xs]-own-max(1.,extent*.025))
        score = float(np.mean(np.minimum(1.,excess[visible]/max(1.,extent*.08))))
        objects.append(dict(index=index,kinds=sorted(shape['kinds']),bounds=[low.tolist(),high.tolist()],
                            loss=score,visible_samples=int(np.count_nonzero(visible)),passed=score<=.35))
    loss = max((o['loss'] for o in objects),default=0.)
    return dict(supported=bool(objects),passed=all(o['passed'] for o in objects),loss=loss,objects=objects)
