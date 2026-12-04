import unittest
import xml.etree.ElementTree as ET
from plantuml import convert, EXAMPLE
from layout import NS, arrange

class RoutingTest(unittest.TestCase):
    def check_route(self,code):
        xml=convert(code)
        self.assertEqual(arrange(xml),xml)
        root=ET.fromstring(xml)
        boxes=[]
        for sh in root.findall('.//bpmndi:BPMNShape',NS):
            if not sh.get('bpmnElement','').startswith('Node_'): continue
            b=sh.find('dc:Bounds',NS)
            x,y,w,h=[float(b.get(k)) for k in ('x','y','width','height')]
            boxes.append((x,y,x+w,y+h))
        for edge in root.findall('.//bpmndi:BPMNEdge',NS):
            pts=[(float(p.get('x')),float(p.get('y'))) for p in edge.findall('di:waypoint',NS)]
            for a,b in zip(pts,pts[1:]):
                self.assertTrue(a[0]==b[0] or a[1]==b[1],(a,b))
                for l,t,r,bt in boxes:
                    if a[1]==b[1]: self.assertFalse(t<a[1]<bt and max(a[0],b[0])>l+.01 and min(a[0],b[0])<r-.01,(edge.get('id'),a,b,(l,t,r,bt)))
                    else: self.assertFalse(l<a[0]<r and max(a[1],b[1])>t+.01 and min(a[1],b[1])<bt-.01)
    def test_example(self): self.check_route(EXAMPLE)
    def test_nested(self): self.check_route('start\nif (A?) then (Yes)\n:A;\nif (B?) then (Yes)\n:B;\nelse (No)\n:C;\nendif\nelse (No)\n:D;\nendif\nstop')
    def test_loop(self): self.check_route('start\nwhile (Again?) is (Yes)\n:A;\n:B;\nendwhile (No)\nstop')
    def test_lanes(self): self.check_route('''|A|
start
if (Give?) then (Yes)
if (Point?) then (Yes)
:Bring;
|B|
:Inspect;
if (OK?) then (Yes)
:Accept;
:Sort;
:Group;
:Place;
else (No)
:Explain;
endif
else (No)
|C|
:Publish;
endif
else (No)
|A|
:Search;
endif
stop''')
    def test_parallel(self): self.check_route('start\nfork\n:A;\nfork again\n:B;\nend fork\nstop')

if __name__=='__main__': unittest.main()
