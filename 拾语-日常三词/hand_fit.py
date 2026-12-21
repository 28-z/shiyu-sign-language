"""Adjust unposed finger chains and their skin before either hand is rigged."""
from mathutils import Vector

# In order from the hand to the tips. The first thumb link lies inside
# the palm. Keep most of that length to avoid narrowing the first web.
LENGTH = {
    1: (.94, .79, .83),
    2: (1.025, 1.025, 1.01),
    3: (.99, .99, .99),
    4: (.98, .98, .985),
    5: (1.015, 1.025, 1.02),
}

def refit(data):
    bones=data['bones']
    groups=data['groups']
    source=list(map(Vector, data['verts']))
    offsets=[Vector() for v in source]
    total=[0.0]*len(source)
    for pairs in groups.values():
        for i,weight in pairs:
            total[i]+=weight
    for f,scales in LENGTH.items():
        shift=Vector()
        before=after=0.
        for j,scale in enumerate(scales,1):
            name=f'finger{f}-{j}.R'
            a,b,parent=bones[name]
            head=Vector(a)
            axis=Vector(b)-head
            delta=(scale-1.)*axis
            # Move each vertex along its own phalanx. Blend the cumulative
            # shifts across knuckles with the original skinning weights.
            for i,weight in groups[name]:
                t=(source[i]-head).dot(axis)/axis.length_squared
                t=max(0.,min(1.,t))
                offsets[i]+=(shift+t*delta)*(weight/total[i])
            bones[name]=[list(head+shift),list(Vector(b)+shift+delta),parent]
            shift+=delta
            before+=axis.length
            after+=axis.length*scale
        print('finger',f,'length cm',round(before,3),'->',round(after,3))
    data['verts']=[list(v+d) for v,d in zip(source,offsets)]
