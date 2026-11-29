"""Same household assertions, private half-resolution texture fixture; not a High visual/performance qualification."""
import interface_qa as I
import check_residential_dressing as H
from interface_qa import S,qa
original=qa.launch
def launch(*args,**kwargs):
    video=dict(kwargs.get('video') or {});video['textureLimit']=1;kwargs['video']=video
    return original(*args,**kwargs)
qa.launch=launch
S.report['privateProfile']={'resolution':[1920,1080],'renderScale':1,'textureLimit':1,'purpose':'Unchanged traversal and actor assertions only; not full-texture High visual or performance qualification'}
if __name__=='__main__':S.run(H.body)
