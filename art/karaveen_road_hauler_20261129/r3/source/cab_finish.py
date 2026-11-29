"""Fixed side quarterlights and faceted nose cap for the enclosed cab."""
def install(h, bpy):
    h.PARENT=bpy.data.objects['RH_cab_tilt']
    for s in (-1,1):
        # Behind the fixed A-pillar and ahead of the swinging door hinge.
        # Stop the rear seal forward of the hinge knuckles at x=-3.25.
        y=s*1.211
        outline=[(-3.95,y,1.91),(-3.30,y,1.89),(-3.30,y,3.03)]
        face=outline if s<0 else list(reversed(outline))
        h.plate('R3_quarterlight',face,'glass')
        h.frame('R3_quarterlight_weatherstrip',outline,.031,'rubber',True)
        h.pipe('R3_quarterlight_stile',[(-3.30,y,1.87),(-3.30,y,3.08)],.033,'indigo')
        # The upper nose is a separate folded deflector with a dark undercut
        # above the lamps. Keep it short of the windscreen's lower seal.
        lo,hi=sorted((s*.018,s*1.174))
        h.profile('R3_nose_deflector',[(-4.345,1.70),(-4.326,1.77),(-4.137,1.964),
                  (-4.092,1.933),(-4.20,1.78),(-4.30,1.69)],lo,hi,'ivory_lower',.012)
        h.pipe('R3_deflector_lip',[(-4.337,lo,1.696),(-4.337,hi,1.696)],.015,'rust')
        for yy in (.17,.92):
            h.bolt('R3_deflector_rivet',(-4.229,s*yy,1.873),(-.73,0,.68),.014)
    glass=h.S.matdb['glass']
    shader=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Alpha'].default_value=.55
    shader.inputs['Roughness'].default_value=.23
    glass.diffuse_color=(.035,.07,.09,.55)
