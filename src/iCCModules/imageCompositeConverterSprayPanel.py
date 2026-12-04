"""Fit an explicitly decomposed humidifier from pixels, without vector samples.

The panel, rail, dashed frame, individual nozzles and individual three-ray
sprays retain separate parameters and local search objectives. No filename,
catalogue coordinates or stored SVG participates in detection or fitting.
"""
from __future__ import annotations
from src.iCCModules.imageCompositeConverterNativeRegistration import native_renderer, register_native, description_supported

import time
import re
import numpy as np

from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search, pixel_quality
from src.iCCModules.imageCompositeConverterSearchPortfolio import progress

SOURCE = 'raster_spray_panel_v1'


def _description_text(description):
    text = (str(description or '').casefold().replace('sprueh', 'sprüh')
            .replace('dues', 'düs').replace('anschluess', 'anschlüss'))
    return re.sub(r'\bgestricelt(\w*)', r'gestrichelt\1', text)


def spray_contract(description):
    text = _description_text(description)
    return (all(t in text for t in ('rechteck', 'balken', 'gestrichelt', 'sprüh','horizontal','verlauf'))
            and any(t in text for t in ('düs', 'queranschlüss'))
            and not any(t in text for t in ('zickzack', 'andreaskreuz', 'kreis', 'vertikaler verlauf','durchgezogen'))
            and not re.search(r'\b(?:kein\w*|ohne)\s+(?:düs|queranschlüss|sprüh|balken|farbverlauf|rahmen)',text))


def _dashed_spray_rays(description):
    text = _description_text(description)
    pattern = (r'gestrichelt\w*\s+(?:(?:hell)?grau\w*\s+)?(?:linien|strahlen|sprüh)'
               r'|(?:linien|strahlen|sprühstrahlen)\s+(?:sind|bestehen aus)\s+'
               r'(?:fein\s+)?gestrichelt')
    return any(not re.search(r'\b(?:kein\w*|ohne|nicht)\s+(?:fein\s+)?$',text[:m.start()])
               for m in re.finditer(pattern,text))


def validate_dashed_spray_rays(svg, expected):
    """Check the explicit ray-count/paint claim even outside this fitter.

    This is a bounded deliverable assertion, not the full geometric scene
    contract. Rectangular frame dashes cannot stand in for missing rays.
    """
    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
    from src.iCCModules.imageCompositeConverterDashedRectangles import _straight_path_endpoints
    observed = 0
    def visit(node, inherited):
        nonlocal observed
        tag = node.tag.rsplit('}', 1)[-1]
        if tag in {'defs', 'clipPath', 'mask', 'symbol', 'pattern', 'marker'} or node.get('display') == 'none':
            return
        attrs = dict(inherited, **node.attrib)
        if attrs.get('visibility') == 'hidden' or re.fullmatch(r'[+]?0+(?:\.0*)?%?',attrs.get('opacity','1')):
            return
        if tag in {'line', 'path'} and attrs.get('stroke', 'none') != 'none':
            try:
                pattern = [float(v) for v in re.split(r'[\s,]+', attrs.get('stroke-dasharray', 'none').strip())]
                ends = (_straight_path_endpoints(node.get('d','')) if tag == 'path' else
                        tuple(float(node.get(k,'0')) for k in ('x1','y1','x2','y2')))
                if ends is not None and pattern and np.isfinite(pattern).all() and min(pattern) > 0:
                    length = float(np.hypot(ends[2]-ends[0],ends[3]-ends[1]))
                    if len(pattern)%2:
                        pattern *= 2
                    period = sum(pattern)
                    phase = float(attrs.get('stroke-dashoffset','0'))%period
                    if (np.isfinite([length,period,phase]).all() and 0 < length/min(pattern) <= 4096
                            and float(attrs.get('stroke-width','1')) > 0
                            and float(attrs.get('stroke-opacity','1')) > 0):
                        cursor = -phase
                        for _ in range(int(length/min(pattern))+2):
                            for index,span in enumerate(pattern):
                                if index%2 and min(length,cursor+span)-max(0,cursor) > 1e-9:
                                    observed += 1
                                    break
                                cursor += span
                            else:
                                continue
                            break
            except (ValueError, OverflowError, ZeroDivisionError):
                pass
        for child in node:
            visit(child, attrs)
    visit(ET.fromstring(inline_simple_svg_styles(svg)), {})
    if observed != expected:
        raise ValueError(f'missing_described_dashed_spray_rays: expected={expected}, observed={observed}')


def _runs(mask):
    indices = np.flatnonzero(mask)
    return np.split(indices, np.flatnonzero(np.diff(indices) > 1)+1) if len(indices) else []


def _nozzle_groups(signal):
    # The housing's top/bottom rims are darker than subpixel nozzle strokes.
    # Let only the interior set the contrast threshold, before pitch checks.
    interior = signal[2:-2]
    threshold = max(18, float(interior.max())*.35) if len(interior) else 18
    return [r for r in _runs(signal > threshold) if r[0] > 1 and r[-1] < len(signal)-2]


def fit_spray_panel(width, height, *, description, image, render_fn, error_fn):
    render_fn = native_renderer(render_fn, image)
    if not spray_contract(description):
        return None
    dashed_rays = _dashed_spray_rays(description)
    dash_enabled=False
    ray_dashes=[]
    ray_shifts=[]
    description_supported()
    arr = np.asarray(image)
    if (arr.shape != (height,width,3) or min(width,height) < 20 or max(width,height) > 512
            or not np.isfinite(arr).all() or np.max(np.ptp(arr.astype(float),axis=2)) > 12):
        return None
    pixels = arr.astype(float)
    gray = pixels.mean(axis=2)
    session = current_search()
    if session and session.time_reason():
        return None
    border=np.concatenate((pixels[0],pixels[-1],pixels[:,0],pixels[:,-1]))
    observed_crop=bool(session and np.any(np.max(np.abs(border-255.),axis=1)>5))
    ys, xs = np.nonzero(gray < 235)
    if len(xs) < 50:
        return None
    x,y,X,Y = xs.min(),ys.min(),xs.max()+1,ys.max()+1
    w,h = X-x,Y-y
    if not h > w >= 20:
        return None
    scale = w/40.
    profile = np.median(gray[y+2:Y-2,x:X],axis=0)
    fill = np.percentile(gray[y+1:Y-1,x:X],98,axis=0)
    # Two independently observed right-hand troughs bound the dashed frame.
    troughs = [i for i in range(max(3,int(w*.35)),w-2)
               if profile[i] <= min(profile[i-1],profile[i+1]) and profile[i] < max(profile[i-1],profile[i+1])-8]
    trough_groups=[]
    for i in troughs:
        if trough_groups and i-trough_groups[-1][-1] <= 2:
            trough_groups[-1].append(i)
        else:
            trough_groups.append([i])
    if len(trough_groups) != 2:
        return None
    left,right = [int(np.mean(g)) for g in trough_groups]
    left_position,right_position = [x+float(np.mean(g))+.5 for g in trough_groups]
    if right-left < w*.15:
        return None
    rail = np.flatnonzero((fill-profile > 40) & (np.arange(w) > 0) & (np.arange(w) < w*.2))
    if len(rail) < 1 or np.any(np.diff(rail) != 1):
        return None
    rail_left,rail_right = x+rail[0],x+rail[-1]+1
    # Median samples on either side of the frame supply its underlying fill.
    for edge in (left,right):
        fill[edge] = (fill[edge-1]+fill[edge+1])/2
    top_profile = gray[y:Y,x+left+2:x+right-1].mean(axis=1)
    top = y+1+int(np.argmin(top_profile[1:max(3,h//5)]))
    bottom = Y-max(3,h//5)+int(np.argmin(top_profile[-max(3,h//5):-1]))
    if bottom-top < h*.6:
        return None
    rail_observations = gray[y:Y,int((rail_left+rail_right)/2)] < np.max(fill)-65
    rail_observations[:2] = rail_observations[-2:] = False
    rail_runs = _runs(rail_observations)
    rail_dark = max(rail_runs,key=len) if rail_runs else []
    if len(rail_dark) < h*.5:
        return None
    nozzle_start = int(rail_right)
    nozzle_end = min(x+left-3,nozzle_start+max(2,int(w*.08)))
    contrast = np.maximum(0,fill[None,:]-gray[y:Y,x:X])
    signal = contrast[:,nozzle_start-x:nozzle_end-x].mean(axis=1)
    groups = _nozzle_groups(signal)
    if not 3 <= len(groups) <= 12:
        return None
    nozzle_centers = [y+float(np.average(r+.5,weights=signal[r])) for r in groups]
    pitch = float(np.median(np.diff(nozzle_centers)))
    if pitch < 5*scale or np.max(abs(np.diff(nozzle_centers)-pitch)) > pitch*.25:
        return None
    spray_start = nozzle_end+max(1,int(scale))
    spray_end = x+left-max(2,int(scale*3))
    if spray_end-spray_start < 4:
        return None
    spray_signal = contrast[:,spray_start-x:spray_end-x].sum(axis=1)
    # Select long horizontal paint observations, then associate each with the
    # nearest nozzle. Three-ray geometry is not inferred from a zigzag path.
    centers=[]
    for cy in nozzle_centers:
        lo,hi=max(y+1,int(cy-pitch*.3)),min(Y-1,int(cy+pitch*.3)+1)
        center = lo+int(np.argmax(spray_signal[lo-y:hi-y]))+.5
        if centers and center-centers[-1] < pitch*.5:
            return None
        centers.append(center)
    peak = x+float(np.argmax(fill))+.5
    bg = [x+.5,y+.5,w-1.,h-1.,1.*scale,float(np.median(gray[[y,Y-1],x:X])),
          float(fill[1]),float(np.max(fill)),float(fill[-2]),peak-x-.5,scale]
    # A rail may continue into the bottom rim. Only extend an observed run,
    # never let the separate top/bottom border seed a full-height rail.
    rail_bottom = Y-1 if rail_dark[-1] >= h-3 else y+rail_dark[-1]+1
    rail_p = [float(rail_left),float(y+rail_dark[0]),float(rail_right-rail_left),
              float(rail_bottom-y-rail_dark[0]),float(np.median(profile[rail]))]
    frame = [left_position,top+.5,right_position-left_position,float(bottom-top),.7*scale,
             float(min(profile[left],profile[right])-25),1.*scale,1.*scale,0.]
    nozzles = [[cy,float(nozzle_end-rail_right),1.*scale,2.*scale,
                float(np.percentile(gray[int(cy):int(cy)+1,nozzle_start:nozzle_end],20))]
               for cy in nozzle_centers]
    sprays = [[float(spray_start),cy,float(spray_end-1),float(spray_end-spray_start-2),pitch*.4,
               float(spray_end-spray_start-2),pitch*.4,pitch*.12,.65*scale,175.]
              for cy in centers]

    def ink(value):
        n = int(round(np.clip(value,0,255)))
        return '#'+f'{n:02x}'*3

    def build():
        ox,oy,ow,oh,sw,shade,low,high,end,peak,plateau = bg
        peak = float(np.clip(peak,1,ow-1))
        stops = [(0,low),(max(0,(peak-plateau/2)/ow),high),
                 (min(1,(peak+plateau/2)/ow),high),(1,end)]
        content = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
                   '<desc>Luftbefeuchter mit getrennt registriertem Gehäuse, Balken, gestricheltem Rahmen, Düsen und Sprühnebel.</desc>'
                   '<defs><linearGradient id="housing-fill" x1="0%" y1="0%" x2="100%" y2="0%">'
                   + ''.join(f'<stop offset="{o:.7f}" stop-color="{ink(c)}"/>' for o,c in stops)
                   + '</linearGradient></defs>'
                   +f'<g id="background"><rect x="{ox:.6f}" y="{oy:.6f}" width="{ow:.6f}" height="{oh:.6f}" fill="url(#housing-fill)" stroke="{ink(shade)}" stroke-width="{sw:.6f}"/></g>')
        rx,ry,rw,rh,shade = rail_p
        content += f'<g id="left-rail"><rect x="{rx:.6f}" y="{ry:.6f}" width="{rw:.6f}" height="{rh:.6f}" fill="{ink(shade)}"/></g>'
        fx,fy,fw,fh,sw,shade,dash,gap,offset = frame
        content += (f'<g id="dashed-frame"><rect x="{fx:.6f}" y="{fy:.6f}" width="{fw:.6f}" height="{fh:.6f}" fill="none" '
                    f'stroke="{ink(shade)}" stroke-width="{sw:.6f}" stroke-dasharray="{dash:.6f} {gap:.6f}" stroke-dashoffset="{offset:.6f}"/></g>')
        content += '<g id="nozzles">'
        for i,(cy,length,tip,shoulder,shade) in enumerate(nozzles):
            a,b,c = rx+rw,rx+rw+length*.35,rx+rw+length
            pts = [(a,cy-shoulder/2),(b,cy-tip/2),(c,cy-tip/2),(c,cy+tip/2),(b,cy+tip/2),(a,cy+shoulder/2)]
            content += f'<polygon id="nozzle-{i+1}" points="'+ ' '.join(f'{u:.6f},{v:.6f}' for u,v in pts)+f'" fill="{ink(shade)}"/>'
        content += '</g><g id="spray-mists">'
        for i,(ax,cy,bx,upper,rise,lower,fall,gap,sw,shade) in enumerate(sprays):
            content += f'<g id="spray-{i+1}" stroke="{ink(shade)}" stroke-width="{sw:.6f}" stroke-linecap="butt">'
            for j,(a,b,c,d) in enumerate([(ax,cy-gap,ax+upper,cy-rise),(ax,cy,bx,cy),(ax,cy+gap,ax+lower,cy+fall)]):
                dash_attrs=''
                if dash_enabled:
                    a,b,c,d=np.array([a,b,c,d])+ray_shifts[i][j]
                    dash,space,offset,stroke_width,paint=ray_dashes[i][j]
                    dash_attrs=(f' stroke-dasharray="{dash:.6f} {space:.6f}" stroke-dashoffset="{offset:.6f}"'
                                f' stroke-width="{stroke_width:.6f}" stroke="{ink(paint)}"')
                content += f'<line x1="{a:.6f}" y1="{b:.6f}" x2="{c:.6f}" y2="{d:.6f}"{dash_attrs}/>'
            content += '</g>'
        content+='</g></svg>'
        if observed_crop:
            from src.iCCModules.imageCompositeConverterCanvas import observed_viewport_crop
            content=observed_viewport_crop(content,width,height)
        return content

    def valid():
        vectors = [bg,rail_p,frame,*nozzles,*sprays]
        if not all(np.isfinite(v).all() for v in vectors):
            return False
        if dash_enabled and any(not (np.isfinite(v).all() and .4*scale <= v[0] and .25*scale <= v[1]
                and 1.2*scale <= v[0]+v[1] <= 3.5*scale and .4 <= v[0]/(v[0]+v[1]) <= .8
                and .25*scale <= v[3] <= 1.6*scale and 130 <= v[4] <= 215)
                for group in ray_dashes for v in group):
            return False
        if dash_enabled:
            for i,(ax,cy,bx,upper,rise,lower,fall,gap,*_) in enumerate(sprays):
                ends=[(ax,cy-gap,ax+upper,cy-rise),(ax,cy,bx,cy),(ax,cy+gap,ax+lower,cy+fall)]
                for j,(base,shift) in enumerate(zip(ends,ray_shifts[i])):
                    a,b,c,d=np.array(base)+shift
                    if (not np.isfinite(shift).all() or np.max(np.abs(shift))>.75*scale
                            or not rail_p[0]+rail_p[2]+.2*scale<a<c<frame[0]-.5*scale
                            or (j==0 and d>=b) or (j==2 and d<=b)
                            or (j==1 and abs(d-b)>.35*scale)):
                        return False
        if not (0 < bg[4] < 3*scale and bg[2] > w*.8 and bg[3] > h*.8 and 0 <= bg[10] <= w*.15):
            return False
        if not (0 < rail_p[2] < w*.15 and h*.5 < rail_p[3] <= h+2):
            return False
        if not (0 < frame[4] < 2*scale and .2*scale <= min(frame[6:8]) and max(frame[6:8]) < 5*scale):
            return False
        if not (x+w*.3 < frame[0] < frame[0]+frame[2] < X and y < frame[1] < frame[1]+frame[3] < Y):
            return False
        for cy,length,tip,shoulder,shade in nozzles:
            # Keep the observed tapered shoulder. Equal widths collapse the
            # six-vertex nozzle into a rectangle in the saved vector inventory.
            if not (y < cy < Y and .3*scale < length < w*.16
                    and .2*scale < tip and tip+.05*scale <= shoulder < pitch*.4):
                return False
        for ax,cy,bx,upper,rise,lower,fall,gap,sw,shade in sprays:
            if not (rail_p[0]+rail_p[2] < ax < bx < frame[0]-scale and
                    2*scale < min(upper,lower) < max(upper,lower)+1 and
                    ax+max(upper,lower) < frame[0]-scale and
                    0 < gap < min(rise,fall) < max(rise,fall)+1 and
                    max(rise,fall) < pitch*.55 and .1*scale < sw < 2*scale):
                return False
        return all(0 <= v <= 255 for v in [*bg[5:9],rail_p[4],frame[5],*[n[4] for n in nozzles],*[s[9] for s in sprays]])

    evaluations = 0
    stages = []
    component_masks = {}
    cache = {}

    def measure(mask=None):
        nonlocal evaluations
        if not valid() or (session and session.time_reason()):
            return None
        content = build()
        if content in cache:
            raster = cache[content]
        else:
            raster = render_fn(content,width,height)
            evaluations += 1
            if session:
                session.evaluations += 1
            if raster is None:
                return None
            if len(cache) > 128:
                cache.clear()
            cache[content] = raster
        error = float(error_fn(arr,raster))
        if not np.isfinite(error):
            return None
        if session and session.is_reference(arr):
            session.observe(error,evaluation=False)
        delta = np.square(pixels-raster.astype(float)).mean(axis=2)
        loss = float(delta[mask].mean() if mask is not None else delta.mean())
        return loss,error,content,raster

    initial = measure()
    if initial is None:
        return None

    def refine(name, vector, mask, factors, steps=(1.,.5,.25,.125,.0625), rounds=3,objective_mask=None):
        component_masks[name] = mask
        fit_mask = mask if objective_mask is None else objective_mask
        begin = time.monotonic()
        count = evaluations
        best = measure(fit_mask)
        if best is None:
            return False
        before = best[0]
        ray_stage = '_ray_' in name
        local_target = .00195 if ray_stage else .0015
        component_satisfactory = bool(session and ray_stage and best[0]/255**2<=local_target)
        for step in (() if component_satisfactory else steps):
            for _ in range(rounds):
                improved = False
                for index,factor in enumerate(factors):
                    if not factor:
                        continue
                    for sign in (-1,1):
                        previous = vector[index]
                        vector[index] += sign*step*factor
                        candidate = measure(fit_mask)
                        if candidate is not None and candidate[0] < best[0]-1e-8:
                            best = candidate
                            improved = True
                        else:
                            vector[index] = previous
                        if session and session.time_reason():
                            stages.append(dict(component=name,completed=False,evaluations=evaluations-count))
                            return False
                        if session and ray_stage and best[0]/255**2 <= local_target:
                            component_satisfactory = True
                            break
                    if component_satisfactory:
                        break
                # Leave time for the remaining native parts once this part
                # already has a margin below the unchanged .002 local gate.
                # Standalone registrations retain their full refinement.
                component_satisfactory = bool(session and name!='left_rail' and best[0]/255**2 <= local_target)
                if not improved or component_satisfactory:
                    break
            if component_satisfactory:
                break
        def native_measure(v):
            vector[:] = v
            measured = measure(fit_mask)
            return None if measured is None else (measured[0], measured[2], measured[3], measured[1])

        # The part loss remains intermediate. The complete panel and every
        # local part gate below still decide whether this construction passes.
        roles = (('left', 'top', 'width', 'height', 'stroke', 'rim_gray', 'left_gray', 'peak_gray',
                  'right_gray', 'peak_x', 'shade_width') if vector is bg else
                 ('left', 'top', 'width', 'height', 'gray') if vector is rail_p else
                 ('left', 'top', 'width', 'height', 'stroke', 'gray', 'dash', 'gap', 'phase') if vector is frame else
                 ('center_y', 'length', 'stroke', 'height', 'gray') if any(vector is v for v in nozzles) else
                 ('left', 'center_y', 'right', 'upper_length', 'upper_height', 'lower_length',
                  'lower_height', 'center_width', 'stroke', 'gray') if any(vector is v for v in sprays) else
                 ('dash', 'gap', 'phase', 'stroke', 'gray') if len(vector) == 5 else
                 ('start_dx', 'start_dy', 'end_dx', 'end_dy'))
        fitted, native_best, adapter = register_native(vector,
            (best[0], best[2], best[3], best[1]), native_measure, image=arr,
            source='spray_panel_'+name, names=roles,
            # These stages are revisited after their dependent geometry is
            # fitted. Spend the larger coupled search on unresolved final rays,
            # and preserve a part that already passes its actual local gate.
            steps=factors, valid=lambda v: np.isfinite(v).all(), proposals=4 if ray_stage else 8,
            satisfactory=lambda measured: measured[0]/255**2 <= .002, objective='masked_part')
        vector[:] = fitted
        best = native_best[0], native_best[3], native_best[1], native_best[2]
        record = dict(component=name,completed=True,evaluations=evaluations-count,search_adapter=adapter,
                      seconds=round(time.monotonic()-begin,4),initial_local_mse=before,local_mse=best[0])
        stages.append(record)
        progress(SOURCE,event='component_fitted',**record)
        return True

    yy,xx = np.indices((height,width))
    clean = np.zeros((height,width),bool)
    clean[y:Y,x:X] = abs(gray[y:Y,x:X]-fill[None,:]) < 4
    clean[[y,Y-1],x:X] = True
    clean[y:Y,X-1] = True
    if not refine('background',bg,clean,[scale]*5+[8]*4+[scale,scale]):
        return None
    rail_mask = (xx >= rail_left-1)&(xx <= rail_right+1)&(yy >= y+rail_dark[0]-1)
    if not refine('left_rail',rail_p,rail_mask,[scale]*4+[8]):
        return None
    frame_mask = ((xx >= x+left-2)&(xx <= x+right+2)&(yy >= top-1)&(yy <= bottom+1)
                  & ((abs(xx+.5-(x+left+.5)) < 2*scale)
                     | (abs(xx+.5-(x+right+.5)) < 2*scale)
                     | (abs(yy+.5-(top+.5)) < 2*scale)
                     | (abs(yy+.5-(bottom+.5)) < 2*scale)))
    # Discrete dash hypotheses cross phase/period valleys before local search.
    best = measure(frame_mask)
    if best is None:
        return None
    saved = frame.copy()
    rows = np.arange(top+2,bottom-1)+.5
    observed = gray[top+2:bottom-1,x+left:x+left+1]
    observed = observed-observed.mean(axis=0)
    periods = np.linspace(max(2.01,1.8*scale),6*scale,800)
    def periodic_strength(period):
        design = np.c_[np.cos(rows*2*np.pi/period),np.sin(rows*2*np.pi/period),np.ones(len(rows))]
        coefficients = np.linalg.lstsq(design,observed,rcond=None)[0]
        return float(np.square(coefficients[:2]).sum())
    period = max(periods,key=periodic_strength)
    if periodic_strength(period) < 25:
        return None
    for duty in (.5,.65,.8):
        for phase in np.arange(4 if session else 16)/(4 if session else 16):
            for shade in (100.,125.,150.):
                for stroke_width in (.7*scale,1.*scale):
                    frame[4:9] = [stroke_width,shade,period*duty,period*(1-duty),period*phase]
                    candidate=measure(frame_mask)
                    if candidate is not None and candidate[0] < best[0]:
                        best,saved = candidate,frame.copy()
    frame[:] = saved
    if not refine('dashed_frame',frame,frame_mask,[scale]*5+[8]+[0.,0.,scale],steps=(.25,.125,.0625,.03125)):
        return None
    for i,vector in enumerate(nozzles):
        mask = (xx >= rail_right-1)&(xx <= nozzle_end+1)&(abs(yy+.5-nozzle_centers[i]) < pitch*.25)
        if not refine(f'nozzle_{i+1}',vector,mask,[scale]*4+[8]):
            return None
    for i,vector in enumerate(sprays):
        mask = (xx >= spray_start-1)&(xx <= x+left-2)&(abs(yy+.5-centers[i]) <= pitch*.5)
        if not refine(f'spray_{i+1}',vector,mask,[scale]*9+[8]):
            return None
    if dashed_rays:
        ray_dashes[:]=[[[1.1*scale,.55*scale,0.,s[8],s[9]] for _ in range(3)] for s in sprays]
        ray_shifts[:]=[[[0.]*4 for _ in range(3)] for _ in sprays]
        dash_enabled=True
        if session:
            # One complete render measures all fifteen fixed observed masks.
            # Their independent coarse proposals need not repaint the entire
            # panel fifteen times. Combined winners are remeasured and refined
            # individually below; no independent score grants acceptance.
            records=[]
            for i,(ax,cy,bx,upper,rise,lower,fall,gap,sw,shade) in enumerate(sprays):
                base=float(np.mean(fill[max(0,int(ax-x)):int(bx-x)+1]))
                for j,(a,b,c,d) in enumerate([(ax,cy-gap,ax+upper,cy-rise),(ax,cy,bx,cy),
                                             (ax,cy+gap,ax+lower,cy+fall)]):
                    length=np.hypot(c-a,d-b)
                    along=((xx+.5-a)*(c-a)+(yy+.5-b)*(d-b))/length
                    across=abs((xx+.5-a)*(d-b)-(yy+.5-b)*(c-a))/length
                    mask=(along>=-.5)&(along<=length+.5)&(across<=1.25*scale)
                    records.append((ray_dashes[i][j],mask,base,sw,shade))
            measured=measure()
            if measured is None:
                return None
            delta=np.square(pixels-measured[3].astype(float)).mean(axis=2)
            losses=[float(delta[mask].mean()) for _,mask,*_ in records]
            saved=[vector.copy() for vector,*_ in records]

            def score_dash_batch():
                measured=measure()
                if measured is not None:
                    delta=np.square(pixels-measured[3].astype(float)).mean(axis=2)
                    for k,(vector,mask,*_) in enumerate(records):
                        loss=float(delta[mask].mean())
                        if loss<losses[k]-1e-8:
                            losses[k],saved[k]=loss,vector.copy()
                return not session.time_reason()

            for period in np.linspace(1.25,3.5,7)*scale:
                for duty in (.6,.8):
                    for compensate in (True,False):
                        for vector,mask,base,sw,shade in records:
                            paint=float(np.clip(base-(base-shade)/duty,130,215)) if compensate else shade
                            vector[:]=[period*duty,period*(1-duty),0.,sw,paint]
                        if not score_dash_batch():
                            return None
            for phase in np.arange(6)/6:
                for k,(vector,*_) in enumerate(records):
                    vector[:]=saved[k]
                    vector[2]=(vector[0]+vector[1])*phase
                if not score_dash_batch():
                    return None
            for k,(vector,*_) in enumerate(records):
                vector[:]=saved[k]
        for i,(ax,cy,bx,upper,rise,lower,fall,gap,sw,shade) in enumerate(sprays):
            ends=[(ax,cy-gap,ax+upper,cy-rise),(ax,cy,bx,cy),(ax,cy+gap,ax+lower,cy+fall)]
            base=float(np.mean(fill[max(0,int(ax-x)):int(bx-x)+1]))
            for j,(a,b,c,d) in enumerate(ends):
                length=np.hypot(c-a,d-b)
                along=((xx+.5-a)*(c-a)+(yy+.5-b)*(d-b))/length
                across=abs((xx+.5-a)*(d-b)-(yy+.5-b)*(c-a))/length
                mask=(along>=-.5)&(along<=length+.5)&(across<=1.25*scale)
                vector=ray_dashes[i][j]
                best=measure(mask)
                if best is None:
                    return None
                saved=vector.copy()
                # Match each observed ray independently. Coupled paint/duty
                # hypotheses retain its ink energy while opening visible gaps.
                # The supervised image budget covers all fifteen rays. Use a
                # coarse period/duty pass followed by phase registration,
                # instead of a full Cartesian grid for every individual ray.
                for period in (() if session else np.linspace(1.25,3.5,19)*scale):
                    for duty in ((.6,.8) if session else (.45,.6,.75)):
                        for phase in ((0.,) if session else np.arange(6)/6):
                            compensated=float(np.clip(base-(base-shade)/duty,130,215))
                            for paint in ((compensated,shade) if session else (compensated,)):
                                vector[:]=[period*duty,period*(1-duty),period*phase,sw,paint]
                                candidate=measure(mask)
                                if candidate is not None and candidate[0]<best[0]:
                                    best,saved=candidate,vector.copy()
                                if session and session.time_reason():
                                    return None
                vector[:]=saved
                if not refine(f'spray_{i+1}_ray_{j+1}_dashes',vector,mask,
                              [scale,scale,scale,scale,8],steps=((.0625,) if session else (.125,.0625,.03125)),
                              rounds=1 if session else 3):
                    return None
        if session:
            # Opening gaps changes the antialiasing along the line centre.
            # Refit the shared ray geometry against the actual dashed paint,
            # then revisit its phase/ink with the original local masks.
            for i,vector in enumerate(sprays):
                # Empty pixels between rays must not dilute registration loss.
                # Fit the shared geometry on the union of the three already
                # observed ray masks, retaining all original acceptance masks.
                ray_mask=np.logical_or.reduce([component_masks[f'spray_{i+1}_ray_{j+1}_dashes'] for j in range(3)])
                if not refine(f'spray_{i+1}',vector,component_masks[f'spray_{i+1}'],
                              [scale]*9+[8],steps=(.25,.125),rounds=1,objective_mask=ray_mask):
                    return None
                for j,dashes in enumerate(ray_dashes[i]):
                    name=f'spray_{i+1}_ray_{j+1}_dashes'
                    if not refine(name,dashes,component_masks[name],[scale,scale,scale,scale,8],steps=(.0625,),rounds=1):
                        return None
                    measured=measure(component_masks[name])
                    if measured is None:
                        return None
                    # Spend endpoint probes on unresolved rays. Already
                    # passing native rays retain their geometry and still
                    # face every original local and full-scene gate below.
                    if measured[0]/255**2<=.002:
                        continue
                    # A shared three-ray seed cannot register every antialiased
                    # endpoint independently. Permit bounded native endpoint
                    # adjustments, scored on each original ray mask.
                    if not refine(name,ray_shifts[i][j],component_masks[name],[scale]*4,
                                  steps=(.25,.125),rounds=1):
                        return None
            # Endpoint registration changes each dash's pixel coverage. Refit
            # paint/phase only for rays still outside the unchanged local gate.
            for i,group in enumerate(ray_dashes):
                for j,dashes in enumerate(group):
                    name=f'spray_{i+1}_ray_{j+1}_dashes'
                    measured=measure(component_masks[name])
                    if measured is None:
                        return None
                    if measured[0]/255**2>.002 and not refine(name,dashes,component_masks[name],
                            [scale,scale,scale,scale,8],steps=(.125,.0625),rounds=1):
                        return None
                    best=measure(component_masks[name])
                    if best is None:
                        return None
                    if best[0]/255**2<=.002:
                        continue
                    # Thin antialiased dashes have coupled width/ink and
                    # translation/phase valleys. A coordinate-only step can
                    # worsen both neighbours of a better native line. Probe
                    # these pairs together on the unchanged observed mask.
                    begin,count=time.monotonic(),evaluations
                    before=best[0]
                    shift=ray_shifts[i][j]
                    saved_dash,saved_shift=dashes.copy(),shift.copy()
                    ax,cy,bx,upper,rise,lower,fall,gap,*_=sprays[i]
                    base=float(np.mean(fill[max(0,int(ax-x)):int(bx-x)+1]))
                    for factor in (.75,1.25,1.5):
                        dashes[:]=saved_dash
                        dashes[3]=saved_dash[3]*factor
                        dashes[4]=float(np.clip(base-(base-saved_dash[4])/factor,130,215))
                        candidate=measure(component_masks[name])
                        if candidate is not None and candidate[0]<best[0]-1e-8:
                            best=candidate
                            saved_dash=dashes.copy()
                        if session.time_reason():
                            return None
                    dashes[:]=saved_dash
                    ends=[(ax,cy-gap,ax+upper,cy-rise),(ax,cy,bx,cy),(ax,cy+gap,ax+lower,cy+fall)]
                    a,b,c,d=np.array(ends[j])+saved_shift
                    direction=np.array([c-a,d-b])/np.hypot(c-a,d-b)
                    for step in (.25,.125):
                        origin_shift,origin_dash=saved_shift.copy(),saved_dash.copy()
                        for dx in (-step,0.,step):
                            for dy in (-step,0.,step):
                                if dx==dy==0.:
                                    continue
                                translation=np.array([dx,dy])*scale
                                for compensate in (False,True):
                                    shift[:]=np.array(origin_shift)+np.tile(translation,2)
                                    dashes[:]=origin_dash
                                    if compensate:
                                        dashes[2]+=float(translation@direction)
                                    candidate=measure(component_masks[name])
                                    if candidate is not None and candidate[0]<best[0]-1e-8:
                                        best=candidate
                                        saved_dash,saved_shift=dashes.copy(),list(shift)
                                    if session.time_reason():
                                        return None
                        shift[:],dashes[:]=saved_shift,saved_dash
                        if best[0]/255**2<=.00195:
                            break
                    record=dict(component=name,completed=True,evaluations=evaluations-count,
                                seconds=round(time.monotonic()-begin,4),initial_local_mse=before,
                                local_mse=best[0],coupled=True)
                    stages.append(record)
                    progress(SOURCE,event='component_fitted',**record)
    final = measure()
    if final is None or final[1] >= initial[1]-1e-9:
        return None
    delta = np.square(pixels-final[3].astype(float)).mean(axis=2)/255**2
    details = [dict(component=name,normalized_mse=float(delta[mask].mean()),
                    passed=bool(delta[mask].mean() <= .002)) for name,mask in component_masks.items()]
    # The first housing/frame fit sees only initial nozzle/ray geometry. If
    # those parts now pass, revisit the two shared surfaces against the final
    # foreground instead of rejecting their earlier coordinate compromise.
    failed = {d['component'] for d in details if not d['passed']}
    if failed and failed <= {'background', 'dashed_frame'}:
        for name,vector,mask,factors in (
                ('background',bg,clean,[scale]*5+[8]*4+[scale,scale]),
                ('dashed_frame',frame,frame_mask,[scale]*5+[8]+[0.,0.,scale])):
            if name in failed and not refine(name,vector,mask,factors,steps=(.5,.25,.125,.0625,.03125)):
                return None
        final = measure()
        if final is None:
            return None
        delta = np.square(pixels-final[3].astype(float)).mean(axis=2)/255**2
        details = [dict(component=name,normalized_mse=float(delta[mask].mean()),
                        passed=bool(delta[mask].mean() <= .002)) for name,mask in component_masks.items()]
    if session and dashed_rays and not all(d['passed'] for d in details):
        # Judge a late ray repair against the final panel, preserving every
        # part that already passed. Geometry, dash phase and translation need
        # joint alternatives at subpixel boundaries; changing list order cannot
        # cross that local minimum.
        # A later repair of one ray can also move the shared three-ray
        # geometry. Revisit still-failing siblings, keeping every passing mask
        # protected, rather than accepting a one-pass traversal as convergence.
        def ray_endpoints(v):
            ax,cy,bx,upper,rise,lower,fall,gap = v[:8]
            return np.array(((ax,cy-gap,ax+upper,cy-rise),(ax,cy,bx,cy),
                             (ax,cy+gap,ax+lower,cy+fall)))

        for repair_round in range(3):
            if all(d['passed'] for d in details) or session.reason():
                break
            for i in range(len(sprays)):
                for j in range(3):
                    name = f'spray_{i+1}_ray_{j+1}_dashes'
                    if name not in component_masks or next(d for d in details if d['component']==name)['passed']:
                        continue
                    protected = [component_masks[d['component']] for d in details if d['passed']]
                    mask = component_masks[name]
                    coordinates = np.r_[sprays[i], ray_dashes[i][j], ray_shifts[i][j]]
                    sibling_endpoints = ray_endpoints(sprays[i])+np.asarray(ray_shifts[i])
                    def apply_ray_parameters(v):
                        sprays[i][:], ray_dashes[i][j][:] = v[:10], v[10:15]
                        endpoints = ray_endpoints(v)
                        for sibling in range(3):
                            # Shared coordinates may move only the target ray.
                            # Compensate siblings in native endpoint offsets;
                            # the original offset bounds still apply in valid().
                            ray_shifts[i][sibling][:] = (v[15:19] if sibling==j else
                                np.round(sibling_endpoints[sibling]-endpoints[sibling],10))
                    def measure_ray(v):
                        apply_ray_parameters(v)
                        measured = measure(mask)
                        if measured is None:
                            return None
                        delta = np.square(pixels-measured[3].astype(float)).mean(axis=2)/255**2
                        if any(delta[part].mean() > .002 for part in protected):
                            return None
                        return measured[0], measured[2], measured[3], measured[1]
                    initial_ray = measure(mask)
                    if initial_ray is None:
                        return None
                    incumbent = (initial_ray[0], initial_ray[2], initial_ray[3], initial_ray[1])
                    # Subpixel dash periods can alias to a longer, apparently
                    # continuous stroke. Only unresolved rays compare this small
                    # native dash bank; every passing part remains protected.
                    anchor = coordinates.copy()
                    dash_probes = 0
                    periods = np.linspace(1.25, 3.5, 10 if repair_round==0 else 19)*scale
                    duties = (.45, .6, .75) if repair_round==0 else (.45, .5, .6, .75)
                    phases = (0., .25, .5, .75) if repair_round==0 else np.arange(8)/8
                    for period in periods:
                        for duty in duties:
                            for phase in phases:
                                if session.reason() or incumbent[0]/255**2 <= .00195:
                                    break
                                trial = anchor.copy()
                                trial[10:13] = period*duty, period*(1-duty), period*phase
                                candidate = measure_ray(trial)
                                dash_probes += 1
                                if candidate is not None and candidate[0] < incumbent[0]-1e-9:
                                    coordinates, incumbent = trial.copy(), candidate
                    coupled_probes = 0
                    if repair_round and incumbent[0]/255**2 > .00195:
                        # Width/ink and along-line translation/phase can have
                        # improving paired steps while both coordinate steps
                        # lose. Probe those native pairs on the final masks.
                        anchor = coordinates.copy()
                        ax,cy,bx,upper,rise,lower,fall,gap = anchor[:8]
                        background = float(np.mean(fill[max(0,int(ax-x)):int(bx-x)+1]))
                        trials = []
                        for factor in (.75, 1.25, 1.5):
                            trial = anchor.copy()
                            trial[13] *= factor
                            trial[14] = np.clip(background-(background-anchor[14])/factor,130,215)
                            trials.append(trial)
                        ends = ((ax,cy-gap,ax+upper,cy-rise),(ax,cy,bx,cy),(ax,cy+gap,ax+lower,cy+fall))
                        a,b,c,d = np.array(ends[j])+anchor[15:19]
                        direction = np.array([c-a,d-b])/np.hypot(c-a,d-b)
                        for dx in (-.25, 0., .25):
                            for dy in (-.25, 0., .25):
                                if dx==dy==0.:
                                    continue
                                translation = np.array([dx,dy])*scale
                                for compensate in (False, True):
                                    trial = anchor.copy()
                                    trial[15:19] += np.tile(translation,2)
                                    if compensate:
                                        trial[12] += float(translation@direction)
                                    trials.append(trial)
                        # Moving only a line's start changes both its length
                        # and dash origin. Compare that pair explicitly, and
                        # permit shared-base reanchoring with fixed endpoints
                        # when a target's offset alone approaches its bound.
                        for dx in (-.5, -.25, 0., .25, .5):
                            for dy in (-.5, -.25, 0., .25, .5):
                                if dx==dy==0.:
                                    continue
                                displacement = np.array([dx,dy])*scale
                                for endpoint in (0,1,2):
                                    for compensate in (False,True):
                                        trial = anchor.copy()
                                        if endpoint<2:
                                            trial[15+2*endpoint:17+2*endpoint] += displacement
                                        else:
                                            trial[0] += displacement[0]
                                            trial[3] -= displacement[0]
                                            trial[5] -= displacement[0]
                                            trial[1] += displacement[1]
                                            trial[4] += displacement[1]
                                            trial[6] -= displacement[1]
                                            if j==1:
                                                trial[18] -= displacement[1]
                                        if compensate and endpoint!=1:
                                            trial[12] += float(displacement@direction)
                                        trials.append(trial)
                        for trial in trials:
                            if session.reason() or incumbent[0]/255**2 <= .00195:
                                break
                            candidate = measure_ray(trial)
                            coupled_probes += 1
                            if candidate is not None and candidate[0] < incumbent[0]-1e-9:
                                coordinates, incumbent = trial.copy(), candidate
                    apply_ray_parameters(coordinates)
                    fitted, _, adapter = register_native(coordinates,
                        incumbent, measure_ray,
                        image=arr, source='spray_panel_final_'+name+(f'_round_{repair_round+1}' if repair_round else ''),
                        names=('left','center_y','right','upper_length','upper_height','lower_length','lower_height',
                               'center_width','ray_stroke','ray_gray','dash','gap','phase','dash_stroke','dash_gray',
                               'start_dx','start_dy','end_dx','end_dy'),
                        steps=[.125*scale]*8+[.0625*scale,4.,.125*scale,.125*scale,.125*scale,.0625*scale,4.]+[.125*scale]*4,
                        proposals=256, satisfactory=lambda v:v[0]/255**2<=.00195, objective='masked_part')
                    apply_ray_parameters(fitted)
                    final = measure()
                    if final is None:
                        return None
                    delta = np.square(pixels-final[3].astype(float)).mean(axis=2)/255**2
                    details = [dict(component=part,normalized_mse=float(delta[region].mean()),
                        passed=bool(delta[region].mean()<=.002)) for part,region in component_masks.items()]
                    stages.append(dict(component=name,completed=True,search_adapter=adapter,coupled=True,repair_round=repair_round+1,
                                       dash_hypotheses=dash_probes,coupled_hypotheses=coupled_probes,
                                       coupling='preserve_sibling_endpoints'))
    if not all(d['passed'] for d in details):
        progress(SOURCE,event='component_quality_rejected',details=details,
                 parameters=dict(sprays=np.asarray(sprays).tolist(),ray_dashes=np.asarray(ray_dashes).tolist(),
                                 ray_shifts=np.asarray(ray_shifts).tolist()))
        return None
    return dict(svg=final[2],rendered=final[3],error=final[1],initial_error=initial[1],
                source=SOURCE,evaluations=evaluations,parameters=dict(background=bg,rail=rail_p,frame=frame,
                nozzles=nozzles,sprays=sprays,**({'ray_dashes':ray_dashes,'ray_shifts':ray_shifts} if dashed_rays else {})),
                stages=stages,details=details,quality=pixel_quality(arr,final[3]))
