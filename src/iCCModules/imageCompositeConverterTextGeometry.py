"""Native font metrics shared by primitive export and relationship checks."""
import numpy as np
import fitz
from functools import lru_cache

FONTS = {'Arial': ('helv','hebo'), 'Times New Roman': ('tiro','tibo'),
         'Courier New': ('cour','cobo')}


@lru_cache(maxsize=6)
def native_font(family,weight):
    return fitz.Font(FONTS.get(family,FONTS['Arial'])[int(weight)>=600])


def text_bounds(label, size, family='Arial', weight=700, anchor='middle'):
    from src.iCCModules.imageCompositeConverterSystemFonts import system_text_bounds
    installed = system_text_bounds(label, family, weight, anchor)
    if installed is not None:
        return np.asarray(installed)*size
    # Match the Base-14 renderer only when the installed-font renderer is absent.
    font = native_font(family,weight)
    advance = 0.
    bounds = []
    for character in label:
        box = font.glyph_bbox(ord(character))
        if not character.isspace():
            bounds.append([advance+box.x0,-box.y1,advance+box.x1,-box.y0])
        advance += font.glyph_advance(ord(character))
    if not bounds:
        return np.zeros(4)
    boxes = np.asarray(bounds)*size
    result = np.array([boxes[:,0].min(),boxes[:,1].min(),boxes[:,2].max(),boxes[:,3].max()])
    shift = advance*size*({'middle':.5,'end':1.}.get(anchor,0.))
    result[[0,2]] -= shift
    return result


def parameters_from_ink_box(label, box, width, height, family='Arial', weight=700):
    """Map observed ink bounds to the native advance/baseline coordinates."""
    left,top,right,bottom = map(float,box)
    bounds = text_bounds(label,1.,family,weight)
    advance = native_font(family,weight).text_length(label,fontsize=1.)
    if (not np.isfinite([left,top,right,bottom,width,height,advance,*bounds]).all()
            or min(right-left,bottom-top,bounds[2]-bounds[0],bounds[3]-bounds[1],advance,width,height)<=0):
        raise ValueError('Empty observed text bounds')
    size = (bottom-top)/(bounds[3]-bounds[1])
    horizontal_scale = (right-left)/(bounds[2]-bounds[0])
    x = left-bounds[0]*horizontal_scale
    baseline = top-bounds[1]*size
    return np.array([x/width,(baseline-.35*size)/height,
                     advance*horizontal_scale/width,size/height])
