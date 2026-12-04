import unittest
import xml.etree.ElementTree as ET
from bpmn_code import TASKS, EVENTS
from code_examples import examples, DATA_EXAMPLE, MESSAGE_EXAMPLE
from plantuml import convert, EXAMPLE
from layout import NS, arrange

class ExtendedCodeTests(unittest.TestCase):
    def test_examples_are_stable_and_have_unique_ids(self):
        for name,code in examples(EXAMPLE).items():
            with self.subTest(name=name):
                xml=convert(code);root=ET.fromstring(xml)
                ids=[e.get('id') for e in root.iter() if e.get('id')]
                self.assertEqual(len(ids),len(set(ids)))
                self.assertEqual(arrange(xml),xml)

    def test_data_associations_have_real_io_endpoints(self):
        root=ET.fromstring(convert(DATA_EXAMPLE))
        by_id={e.get('id'):e for e in root.iter() if e.get('id')}
        self.assertEqual(len(root.findall('.//bpmn:dataStoreReference',NS)),4)
        for task in root.findall('.//bpmn:serviceTask',NS)+root.findall('.//bpmn:userTask',NS):
            for assoc in task.findall('bpmn:dataInputAssociation',NS):
                source=assoc.findtext('bpmn:sourceRef',namespaces=NS);target=assoc.findtext('bpmn:targetRef',namespaces=NS)
                self.assertIn(by_id[source].tag.rsplit('}',1)[-1],('dataStoreReference','dataObjectReference'))
                self.assertEqual(by_id[target].tag,'{'+NS['bpmn']+'}dataInput')
            for assoc in task.findall('bpmn:dataOutputAssociation',NS):
                source=assoc.findtext('bpmn:sourceRef',namespaces=NS);target=assoc.findtext('bpmn:targetRef',namespaces=NS)
                self.assertEqual(by_id[source].tag,'{'+NS['bpmn']+'}dataOutput')
                self.assertIn(by_id[target].tag.rsplit('}',1)[-1],('dataStoreReference','dataObjectReference'))

    def test_boundary_and_explicit_artifact_lane(self):
        root=ET.fromstring(convert(DATA_EXAMPLE))
        timer=root.find('.//bpmn:boundaryEvent',NS)
        self.assertEqual(timer.get('attachedToRef'),'review')
        self.assertEqual(timer.get('cancelActivity'),'true')
        self.assertEqual(timer.findtext('bpmn:timerEventDefinition/bpmn:timeDuration',namespaces=NS),'PT24H')
        shapes={e.get('bpmnElement'):e.find('dc:Bounds',NS) for e in root.findall('.//bpmndi:BPMNShape',NS)}
        nordsec=next(l for l in root.findall('.//bpmn:lane',NS) if l.get('name')=='NordSec')
        lane=shapes[nordsec.get('id')]
        for ident in ('users','items','signals','history'):
            self.assertGreater(float(shapes[ident].get('y')),float(lane.get('y')))
            self.assertLess(float(shapes[ident].get('y')),float(lane.get('y'))+float(lane.get('height')))

    def test_multiple_pools_do_not_overlap(self):
        root=ET.fromstring(convert(MESSAGE_EXAMPLE))
        pools=[e for e in root.findall('.//bpmndi:BPMNShape',NS) if e.get('bpmnElement').endswith('_pool')]
        a,b=[e.find('dc:Bounds',NS) for e in pools]
        self.assertLess(float(a.get('y'))+float(a.get('height')),float(b.get('y')))
        self.assertEqual(len(root.findall('.//bpmn:messageFlow',NS)),2)

    def test_invalid_connections_are_rejected(self):
        invalid=[
            'process p "P"\nstore s "S"\ntask user a "A"\nflow s -> a',
            'process p "P"\ntask user a "A"\nread a -> a',
            'process p "P"\ngateway event g "G"\ntask user a "A"\nflow g -> a',
            'process p "P"\ntask user a "A"\nmessage a -> a',
            'process p "P"\nboundary timer t on missing "T"',
            'process p "P"\nevent end timer e "E"',
            'process p "P"\ntask user a "A"\ntask user a "Again"',
        ]
        for code in invalid:
            with self.subTest(code=code),self.assertRaises(ValueError): convert(code)

if __name__=='__main__': unittest.main()
