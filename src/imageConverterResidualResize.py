"""Propose bounded native assembly resizing from signed RGB residuals."""
from xml.etree import ElementTree as ET

import numpy as np


def residual_scale(target, rendered, center, bounds):
    """One optical-flow scale step; this predicts a proposal, not acceptance."""
    h,w=target.shape[:2]
    lo=np.maximum(0,np.floor(bounds[0]-1).astype(int))
    hi=np.minimum([w,h],np.ceil(bounds[1]+2).astype(int))
    if np.any(hi-lo<3):
        return None
    y,x=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
    pixels=rendered.astype(float)/255.
    gy,gx=np.gradient(pixels,axis=(0,1))
    jacobian=-(gx[lo[1]:hi[1],lo[0]:hi[0]]*(x-center[0])[...,None]
               +gy[lo[1]:hi[1],lo[0]:hi[0]]*(y-center[1])[...,None])
    residual=(target.astype(float)/255.-pixels)[lo[1]:hi[1],lo[0]:hi[0]]
    energy=float(np.sum(jacobian*jacobian))
    if energy<1e-10:
        return None
    step=float(np.sum(jacobian*residual)/energy)
    extent=max(1.,float(np.max(bounds[1]-bounds[0])))
    step=float(np.clip(step,-min(.08,1./extent),min(.08,1./extent)))
    return step if abs(step)*extent>.01 else None


def residual_resize(svg,target,rendered,turn):
    """Resize one closed part with its internal strokes and attached line ends.

    Native paint/gradients are retained. Existing construction validators decide
    whether the proposed edit preserves the complete scene contract.
    """
    h,w=target.shape[:2]
    return _resize(svg,w,h,turn,lambda center,bounds,count: residual_scale(target,rendered,center,bounds))


def native_resize(svg,width,height,turn,*,conservative=False):
    """Sweep every closed assembly in both size directions, without a raster guess.

    Exhaust all parts before advancing the signed subpixel/pixel step. Small
    parts therefore receive the same proposal coverage as the largest one.
    """
    steps=(-.5,.5,-.25,.25,-.125,.125,-.0625,.0625) if conservative else (-.25,.25,-.5,.5,-1.,1.,-2.,2.)
    def choose_step(center,bounds,count):
        extent=max(1.,float(np.max(bounds[1]-bounds[0])))
        return float(np.clip(steps[(turn//count)%len(steps)]/extent,-.08,.08))
    return _resize(svg,width,height,turn,choose_step)


def _resize(svg,w,h,turn,choose_step):
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    from src.iCCModules.imageCompositeConverterArrowAssertions import _compose,_transform
    from src.iCCModules.imageCompositeConverterCanvas import _dimensions,_mapping
    root=ET.fromstring(svg)
    nodes={};parents={};counter=0
    width,height,view=_dimensions(root,w,h)
    sx,sy,ox,oy=_mapping(root,width,height,view)
    def matrix(values):
        a,b,c,d,e,f=values
        return np.array([[a,c,e],[b,d,f],[0.,0.,1.]])
    def visit(node,parent):
        nonlocal counter
        key=str(counter);counter+=1
        node.set('data-residual-key',key)
        nodes[key]=node;parents[key]=parent
        current=_compose(parent,_transform(node.get('transform','')))
        for child in node:
            visit(child,current)
    visit(root,(sx,0.,0.,sy,ox,oy))
    shapes=native_scene_geometry(ET.tostring(root,encoding='unicode'),viewport=(w,h),ignore_canvas_background=True)
    closed=[s for s in shapes if s.get('paint_visible',True) and
            ('radius' in s or 'ellipse_axes' in s or s['kinds'] & {'rect','square','rhombus','triangle'})]
    if not closed:
        return None
    shape=closed[turn%len(closed)]
    from src.imageConverterTemplateTopology import _segments
    points=np.asarray(_segments(shape)).reshape(-1,2)
    bounds=np.array([points.min(axis=0),points.max(axis=0)])
    center=shape['center']
    step=choose_step(center,bounds,len(closed))
    if step is None:
        return None
    scale=1+step
    affine=np.eye(3);affine[:2,:2]*=scale;affine[:2,2]=center*(1-scale)
    changed=[]
    for part in shapes:
        key=part.get('residual_key')
        if key is None:
            continue
        node=nodes[key]
        pts=part.get('points')
        whole=part is shape
        if 'text' in part['kinds'] and np.all((part['center']>=bounds[0])&(part['center']<=bounds[1])):
            whole=True
        if pts is not None and 'line' in part['kinds']:
            inside=np.all((pts>=bounds[0]-.01)&(pts<=bounds[1]+.01),axis=1)
            whole=bool(np.all(inside))
            if not whole and node.tag.rsplit('}',1)[-1]=='line':
                # Change only endpoints on the parent's contour, leaving the
                # far attachment fixed. Intruding/interior endpoints are not
                # guessed; the normal gates still check the candidate.
                edges=np.asarray(_segments(shape));a,b=edges[:,0],edges[:,1];delta=b-a
                adjusted=pts.copy()
                for i,p in enumerate(pts):
                    t=np.clip(np.sum((p-a)*delta,axis=1)/np.maximum(1e-20,np.sum(delta*delta,axis=1)),0,1)
                    tolerance=.05+.5*np.sqrt(max(0,np.linalg.eigvalsh(shape['stroke_tensor']).max()))
                    if np.min(np.linalg.norm(p-a-t[:,None]*delta,axis=1))<tolerance:
                        adjusted[i]=center+scale*(p-center)
                if not np.array_equal(adjusted,pts):
                    full=matrix(_compose(parents[key],_transform(node.get('transform',''))))
                    local=np.column_stack((adjusted,np.ones(len(adjusted))))@np.linalg.inv(full).T
                    for name,value in zip(('x1','y1','x2','y2'),local[:,:2].ravel()):
                        node.set(name,str(value))
                    changed.append(key)
        if whole:
            parent=matrix(parents[key]);old=matrix(_transform(node.get('transform','')))
            new=np.linalg.inv(parent)@affine@parent@old
            node.set('transform','matrix('+ ' '.join(str(v) for v in
                     (new[0,0],new[1,0],new[0,1],new[1,1],new[0,2],new[1,2]))+')')
            changed.append(key)
    for node in root.iter():
        node.attrib.pop('data-residual-key',None)
    return ET.tostring(root,encoding='unicode'),dict(part=shape['residual_key'],scale=scale,changed_parts=len(changed))
