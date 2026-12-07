"""Optional observed starts for a completely declared native scene.

These measurements only propose parameters for existing objects. They cannot
add shapes, accept a conversion, or replace the population's independent starts.
"""
from __future__ import annotations

import math
import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, geometry


def observed_scene_proposals(program, image, description, *, seed=0, limit=24):
    """Analytic parameter starts for exactly the caller's declared inventory.

    Raster contours propose native primitives, never exported paths. Connected
    contrast outside proposed surfaces can estimate existing straight strokes;
    it cannot declare another object or certify the resulting complete scene.
    """
    if not program or limit<=0:
        return []
    from src.imageConverterDraftSearch import hypotheses
    pixels=np.asarray(image)
    h,w=pixels.shape[:2]
    background=np.median(np.concatenate((pixels[0],pixels[-1],pixels[:,0],pixels[:,-1])),axis=0)
    contrast=np.max(abs(pixels.astype(float)-background),axis=2)
    pool=hypotheses(pixels,description,np.random.default_rng(seed))
    identity=[(obj['id'],obj['kind'],obj.get('label')) for obj in program['objects']]
    lines=[i for i,obj in enumerate(program['objects']) if obj['kind']=='line' and not obj.get('owner')
           and obj.get('role') not in {'diagonal','symbol'}]
    starts=[]; seen=set()

    def add(values):
        values=np.asarray(values,dtype=float).reshape(len(identity),STRIDE).copy()
        if not np.isfinite(values).all():
            return
        key=np.round(values,8).tobytes()
        if key not in seen and len(starts)<limit:
            starts.append(values.ravel()); seen.add(key)

    for proposed,values in pool:
        if [(obj['id'],obj['kind'],obj.get('label')) for obj in proposed['objects']]!=identity:
            continue
        values=values.copy()
        for obj,row in zip(program['objects'],values):
            if obj['kind'] in {'square','circle'}:
                row[3]=row[2]*w/h
        # Measure each proposed surface independently. Applying the final
        # attachment solver here would move the observed parent towards an
        # arbitrary initial line before the line has been measured at all.
        coverage=np.zeros((h,w),dtype='uint8')
        plain=dict(program,relations=[],symmetry_axes=[],description_scene=None)
        plain.pop('symmetric_circle_lines',None)
        shapes=geometry(plain,values,w,h)
        for obj in program['objects']:
            shape=shapes[obj['id']]
            if obj['kind'] in {'line','text'}:
                continue
            if obj['kind'] in {'circle','ellipse'}:
                cv2.ellipse(coverage,tuple(np.rint(shape['center']-.5).astype(int)),
                            tuple(np.maximum(1,np.rint(np.array(shape['size'])/2)).astype(int)),
                            math.degrees(shape['angle']),0,360,1,-1)
            else:
                cv2.fillConvexPoly(coverage,np.rint(shape['points']-.5).astype('int32'),1)
        coverage=cv2.dilate(coverage,np.ones((3,3),dtype='uint8'))
        mask=((contrast>25)&~coverage.astype(bool)).astype('uint8')
        count,labels,stats,_=cv2.connectedComponentsWithStats(mask)
        components=[]
        for component in range(1,count):
            if stats[component,cv2.CC_STAT_AREA]<3:
                continue
            ys,xs=np.nonzero(labels==component)
            points=np.c_[xs+.5,ys+.5]
            weights=contrast[ys,xs]
            center=np.average(points,axis=0,weights=weights)
            centered=points-center
            covariance=(centered*weights[:,None]).T@centered/weights.sum()
            eigenvalues,eigenvectors=np.linalg.eigh(covariance)
            if eigenvalues[-1]<=max(.25,4*eigenvalues[0]):
                continue
            direction=eigenvectors[:,-1]
            if direction[np.argmax(abs(direction))]<0:
                direction=-direction
            projection=centered@direction
            length=float(np.ptp(projection)+1)
            # Coverage integral estimates thickness even with antialiasing.
            core=weights>=np.percentile(weights,75)
            stroke=float(np.clip(weights.sum()/max(1.,np.median(weights[core])*length),.35,.1*min(w,h)))
            position=center+direction*(projection.min()+projection.max())/2
            color=np.median(pixels[ys[core],xs[core]],axis=0)[::-1]/255
            components.append((length,position,direction,stroke,color))
        if lines and len(components)>=len(lines):
            candidate=values.copy()
            for index,component in zip(lines,sorted(components,key=lambda item:item[0],reverse=True)):
                length,center,direction,stroke,color=component
                candidate[index,:6]=[* (center/[w,h]),length/w,1/h,
                    math.atan2(direction[1],direction[0])/(2*math.pi)%1,stroke/(.1*min(w,h))]
                candidate[index,9:12]=color
                # Suppressing a surface also hides the first stroke pixels at
                # its border. Restore the declared anchor by lengthening the
                # line, preserving the measured free endpoint and the parent.
                connections=[rel for rel in program.get('relations',[]) if rel['kind']=='coincident'
                             and program['objects'][index]['id'] in rel['objects']]
                if len(connections)==1:
                    from src.iCCModules.imageCompositeConverterSceneConstraints import anchor
                    relation=connections[0]
                    child=relation['objects'].index(program['objects'][index]['id'])
                    parent=shapes[relation['objects'][1-child]]
                    role=relation['anchors'][child]
                    if parent['kind']!='line' and (role in {'start','end'} or role.startswith('nearest_')):
                        fixed=anchor(parent,relation['anchors'][1-child])
                        endpoints=np.array([center-direction*length/2,center+direction*length/2])
                        free=(endpoints[1 if role=='start' else 0] if role in {'start','end'} else
                              max(endpoints,key=lambda point:float(np.linalg.norm(point-fixed))))
                        vector=free-fixed
                        if role=='end':
                            vector=-vector
                        candidate[index,:3]=[* ((fixed+free)/2/[w,h]),np.linalg.norm(vector)/w]
                        candidate[index,4]=math.atan2(vector[1],vector[0])/(2*math.pi)%1
            add(candidate)
        add(values)
        if len(starts)>=limit:
            break
    return starts


def observed_scene_parameters(program, image):
    if not program:
        return None
    kinds=[o['kind'] for o in program['objects']]
    if sorted(kinds)!=sorted(['circle','line','triangle','triangle','triangle','text']):
        return None
    attached=next((r for r in program['relations'] if r['kind']=='attached'),None)
    if attached is None or attached['direction'] is None:
        return None
    # Canonical coordinates have the actuator on the right. Quarter rotations
    # are exact pixel permutations; text is measured again in original space.
    direction=attached['direction']
    turns=int(round((direction-math.pi)/(math.pi/2)))%4
    pixels=np.rot90(np.asarray(image),turns).astype(float)
    h,w=pixels.shape[:2]
    background=np.median(np.concatenate((pixels[0],pixels[-1],pixels[:,0],pixels[:,-1])),axis=0)
    mask=np.max(abs(pixels-background),axis=2)>35
    ys,xs=np.nonzero(mask)
    if len(xs)<40:
        return None
    contours=cv2.findContours(mask.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
    contour=max(contours,key=cv2.contourArea)[:,0].astype(float)+.5
    arc=contour[contour[:,0]>xs.max()+1-h*.30]
    if len(arc)<8:
        return None
    coeff=np.linalg.lstsq(np.c_[2*arc,np.ones(len(arc))],np.square(arc).sum(axis=1),rcond=None)[0]
    cx,cy=coeff[:2]
    outer=math.sqrt(max(0.,coeff[2]+cx*cx+cy*cy))
    if not 4<outer<h*.48 or np.mean(abs(np.linalg.norm(arc-[cx,cy],axis=1)-outer))>1.:
        return None
    yy,xx=np.indices((h,w),dtype=float)
    head=mask & (xx+.5<cx-outer-1)
    hy,hx=np.nonzero(head)
    if len(hx)<20:
        return None
    top,bottom,left=hy.min()+.5,hy.max()+.5,hx.min()+.5
    samples=[]
    for row in range(int(top)+1,int(top+(cy-top)*.6)):
        cols=np.flatnonzero(head[row])
        if len(cols)>=3 and cols[0]>left+2:
            samples.append([row+.5,cols[0]+.5,cols[-1]+.5])
    if len(samples)<3:
        return None
    samples=np.array(samples)
    fits=[np.polyfit(samples[:,0],samples[:,i],1) for i in (1,2)]
    ax=float(np.mean([np.polyval(f,cy) for f in fits]))
    upper=np.flatnonzero(head[int(top)])+.5
    lower=np.flatnonzero(head[int(bottom)])+.5
    left_rows=np.flatnonzero(head[:,int(left)])+.5
    if min(len(upper),len(lower),len(left_rows))<3 or not left<ax<cx-outer:
        return None
    radius=outer-.75
    p=np.full((len(kinds),STRIDE),.5)
    by_kind={kind:[i for i,k in enumerate(kinds) if k==kind] for kind in set(kinds)}
    def set_shape(i,center,size,angle=0.,stroke=1.5):
        p[i,:6]=[* (np.array(center)/[w,h]),* (np.array(size)/[w,h]),angle/(2*math.pi)%1,
                  stroke/(.1*min(w,h))]
    set_shape(by_kind['circle'][0],[cx,cy],[radius*2]*2,stroke=1.7)
    set_shape(by_kind['line'][0],[(ax+cx-radius)/2,cy],[cx-radius-ax,1],math.pi,2.)
    specs=[([ (ax+left+.5)/2,cy],[ax-left-.5,np.ptp(left_rows)-1],0.),
           ([ax,(cy+top+.5)/2],[cy-top-.5,np.ptp(upper)-1],math.pi/2),
           ([ax,(cy+bottom-.5)/2],[bottom-cy-.5,np.ptp(lower)-1],-math.pi/2)]
    for i,(center,size,angle) in zip(by_kind['triangle'],specs):
        set_shape(i,center,size,angle,1.4)
    # Transform the parameter proposal back to the source coordinate system.
    H,W=image.shape[:2]
    for row in p:
        x,y=row[:2]*[w,h]
        for _ in range(turns):
            x,y=h-y,x
            w,h=h,w
        row[:2]=[x/W,y/H]
        # Reset dimensions after each object's inverse coordinate transform.
        w,h=pixels.shape[1],pixels.shape[0]
        sx,sy=row[2:4]*[w,h]
        row[2:4]=[sx/W,sy/H]
        row[4]=(row[4]+turns*.25)%1
    # Estimate paint on each declared interior, using a linear field rather
    # than importing an SVG, a filename-specific palette or residual contours.
    shapes=geometry(program,p,W,H)
    source=np.asarray(image,dtype=float)
    for obj,row in zip(program['objects'],p):
        shape=shapes[obj['id']]
        coverage=np.zeros((H,W),dtype='uint8')
        if obj['kind']=='triangle':
            cv2.fillConvexPoly(coverage,np.rint(shape['points']-.5).astype('int32'),1)
            core=cv2.erode(coverage,np.ones((3,3),dtype='uint8')).astype(bool)
            iy,ix=np.nonzero(core)
            if len(ix)>5:
                matrix=np.c_[np.ones(len(ix)),ix+.5,iy+.5]
                field=np.linalg.lstsq(matrix,source[core],rcond=None)[0]
                slope=field[1:].mean(axis=1)
                angle=math.atan2(slope[1],slope[0])
                pts=shape['points']; lo=pts.min(axis=0); hi=pts.max(axis=0)
                dx,dy=math.cos(angle),math.sin(angle); extent=(abs(dx)+abs(dy))/2
                center=(lo+hi)/2; span=(hi-lo)*[dx,dy]*extent
                colors=np.array([[1,*(center-span)],[1,*(center+span)]])@field
                row[6:9]=np.clip(colors[0][::-1]/255,0,1)
                row[12:15]=np.clip(colors[1][::-1]/255,0,1)
                row[15]=1.; row[16]=angle/(2*math.pi)%1
        row[9:12]=.55
    circle=shapes['circle_0']; center=circle['center']; radius=circle['size'][0]/2
    yy,xx=np.indices((H,W)); distance=np.hypot(xx+.5-center[0],yy+.5-center[1])
    interior=source[(distance<radius*.8)]
    if not len(interior):
        return None
    fill=np.percentile(interior,85,axis=0)
    glyph=(distance<radius*.8)&(np.mean(fill-source,axis=2)>35)
    gy,gx=np.nonzero(glyph)
    if len(gx)<4:
        return None
    ci=by_kind['circle'][0]; ti=by_kind['text'][0]
    p[ci,6:9]=fill[::-1]/255; p[ci,15]=.5
    p[ti,:2]=center/[W,H]
    p[ti,2:4]=[(np.ptp(gx)+1)/W,(np.ptp(gy)+1)/(.72*H)]
    p[ti,4]=0.; p[ti,6:9]=np.percentile(source[glyph],15,axis=0)[::-1]/255
    return np.clip(p,0.,1.).ravel()
