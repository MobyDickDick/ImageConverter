"""Refine native triangle proportions without deforming surrounding circles."""
import copy
import math
import time
from xml.etree import ElementTree as ET

import numpy as np


def fit_triangles(svg, width, height, consider, *, deadline, session, assertions=None):
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    from src.imageConverterSample import NUMBER
    from src.imageConverterTemplateTopology import _segments, TemplateTopology
    from src.iCCModules.imageCompositeConverterCanvas import _dimensions, _mapping
    from src.iCCModules.imageCompositeConverterArrowAssertions import _compose, _transform
    from src.iCCModules.imageCompositeConverterSceneProgram import triangle_apex
    root = ET.fromstring(svg)
    nodes = list(root.iter())
    displayed_polygons = {}
    cw,ch,view=_dimensions(root,width,height)
    mx,my,ox,oy=_mapping(root,cw,ch,view)
    indices={id(node):index for index,node in enumerate(nodes)}
    def display(node,parent):
        matrix=_compose(parent,_transform(node.get('transform','')))
        a,b,c,d,tx,ty=matrix
        if node.tag.rsplit('}',1)[-1]=='polygon':
            p=np.array([float(v) for v in NUMBER.findall(node.get('points',''))]).reshape(-1,2)
            displayed_polygons[indices[id(node)]]=p@np.array([[a,b],[c,d]])+[tx,ty]
        for child in node:
            display(child,matrix)
    display(root,(mx,0.,0.,my,ox,oy))
    for index,node in enumerate(nodes):
        if node.tag.rsplit('}',1)[-1] == 'polygon':
            node.set('data-triangle-fit-index',str(index))
    try:
        shapes = native_scene_geometry(ET.tostring(root,encoding='unicode'),viewport=(width,height),
                                      ignore_canvas_background=True,include_nodes=True)
    except (ValueError,TypeError,KeyError):
        return
    triangles = []
    claims = [obj for obj in (assertions or {}).get('description_scene',{}).get('objects',[])
              if obj['kind']=='triangle']
    for shape in shapes:
        node=shape.get('_node')
        token=node.get('data-triangle-fit-index') if node is not None else None
        if 'triangle' not in shape['kinds'] or token is None:
            continue
        index = int(token)
        points = np.array([float(v) for v in NUMBER.findall(nodes[index].get('points',''))]).reshape(-1,2)
        if len(points) != 3:
            continue
        displayed = displayed_polygons[index]
        # An equilateral start has three possible apexes. Prefer a vertex
        # already touching another part, independently of SVG IDs/order.
        segments=[segment for other in shapes if other is not shape and 'text' not in other['kinds']
                  for segment in _segments(other)]
        apex = triangle_apex(displayed,segments)
        base = [i for i in range(3) if i != apex]
        tip = points[apex]
        middle = points[base].mean(axis=0)
        direction = tip-middle
        altitude = float(np.linalg.norm(direction))
        if altitude <= 1e-12:
            continue
        axis = direction/altitude
        normal = np.array([-axis[1],axis[0]])
        half = float(np.linalg.norm(points[base[1]]-points[base[0]]))/2
        if float((points[base[0]]-middle)@normal)<0:
            normal=-normal
        claim = next((obj for obj in claims if obj['id']==node.get('id')),None)
        if claim is None:
            # A heterogeneous inventory cannot be assigned by drawing order.
            # Its semantic gate decides ambiguous candidates independently.
            uniform = len({obj.get('equilateral',False) for obj in claims})<=1
            claim = claims[0] if claims and uniform else {}
        triangles.append(dict(index=index,apex=apex,base=base,tip=tip,axis=axis,normal=normal,
                              height=altitude,half=half,equilateral=claim.get('equilateral',False)))
    if not triangles:
        return
    factors = np.ones((len(triangles),2))
    def build(values):
        candidate=copy.deepcopy(root)
        elements=list(candidate.iter())
        for triangle,(height_factor,width_factor) in zip(triangles,values):
            altitude=triangle['height']*height_factor
            half=triangle['half']*width_factor
            if triangle['equilateral']:
                half=altitude/math.sqrt(3)
            tip=triangle['tip'];middle=tip-triangle['axis']*altitude
            points=np.zeros((3,2));points[triangle['apex']]=tip
            points[triangle['base'][0]]=middle+triangle['normal']*half
            points[triangle['base'][1]]=middle-triangle['normal']*half
            elements[triangle['index']].set('points',' '.join(f'{x:.8g},{y:.8g}' for x,y in points))
        for node in elements:
            node.attrib.pop('data-triangle-fit-index',None)
        return ET.tostring(candidate,encoding='unicode')
    best=consider(svg)
    topology=TemplateTopology(svg,width,height)
    # Shared moves give a symmetric pair a feasible path through contact and
    # symmetry gates. Single-instance moves also cover unrelated triangles.
    groups=([list(range(len(triangles)))]+[[i] for i in range(len(triangles))]
            if len(triangles)>1 else [[0]])
    for step in (.3,.15,.06,.02):
        for group in groups:
            for field in (0,1):
                if field==1 and all(triangles[i]['equilateral'] for i in group):
                    continue
                for sign in (-1,1):
                    if time.monotonic()>=deadline or session.reason():
                        return
                    proposal=factors.copy();proposal[group,field]*=1+sign*step
                    candidate=build(proposal)
                    if topology.error(candidate):
                        continue
                    loss=consider(candidate)
                    if loss is not None and loss<best-1e-12:
                        best,factors=loss,proposal
