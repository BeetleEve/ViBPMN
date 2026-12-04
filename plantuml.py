"""Offline PlantUML activity subset to editable BPMN 2.0."""
import re
import xml.etree.ElementTree as ET

EXAMPLE = '''@startuml
|Пользователь|
start
:Открыть NordSec;
if (Нашёл нужную вещь?) then (Да)
  :Открыть объявление;
  :Забрать вещь;
else (Нет)
  :Продолжить поиск;
endif
|Система|
:Обновить статус объявления;
stop
@enduml'''

def convert(code: str) -> str:
    if code.lstrip().startswith('<'):
        from layout import arrange
        try: return arrange(code)
        except ET.ParseError as e: raise ValueError('Некорректный BPMN XML: '+str(e)) from e
    if re.search(r'^\s*(process|task|event|store|data|gateway|boundary)\s', code, re.M):
        from bpmn_code import convert_explicit
        return convert_explicit(code)
    ns = {'bpmn': 'http://www.omg.org/spec/BPMN/20100524/MODEL', 'bpmndi': 'http://www.omg.org/spec/BPMN/20100524/DI', 'dc': 'http://www.omg.org/spec/DD/20100524/DC', 'di': 'http://www.omg.org/spec/DD/20100524/DI'}
    for k, v in ns.items(): ET.register_namespace(k, v)
    def sub(parent, tag, **attrs):
        prefix, name = tag.split(':')
        return ET.SubElement(parent, '{%s}%s' % (ns[prefix], name), {k: str(v) for k,v in attrs.items()})
    root = ET.Element('{%s}definitions' % ns['bpmn'], id='Definitions_1', targetNamespace='https://vibpmn.local')
    proc = sub(root, 'bpmn:process', id='Process_1', isExecutable='false')
    nodes, edges, lanes, stack = [], [], [], []
    lane, previous, pending = '', [], ''
    def node(kind, label=''):
        nonlocal previous, pending
        ident = 'Node_%d' % (len(nodes)+1)
        nodes.append((ident, kind, label, lane))
        for source in previous: edges.append((source, ident, pending))
        previous, pending = [ident], ''
        return ident
    # Join multiline activity labels before line parsing.
    code = re.sub(r':([^;]*);', lambda m: ':' + m[1].replace('\n', ' ').strip() + ';', code)
    for line_no, raw in enumerate(code.splitlines(), 1):
        s = raw.strip()
        if not s or s.startswith(("'", '@', 'title ', 'skinparam ')): continue
        if s.startswith('|') and s.endswith('|'):
            lane = s.strip('|')
            if lane not in lanes: lanes.append(lane)
        elif s.lower() == 'start': node('startEvent')
        elif s.lower() in ('stop','end'):
            node('endEvent'); previous = []
        elif s.startswith(':') and s.endswith(';'): node('task', s[1:-1].replace('\\n','\n'))
        elif s.startswith('if '):
            m = re.fullmatch(r'if\s*\((.*?)\)\s*then(?:\s*\((.*?)\))?', s)
            if not m: raise ValueError(f'Строка {line_no}: ожидается if (условие) then (Да)')
            ident = node('exclusiveGateway', m[1]); stack.append(['if', ident, [], False]); pending = m[2] or 'Да'
        elif s.startswith('else'):
            if not stack or stack[-1][0]!='if': raise ValueError('else без if')
            frame=stack[-1]; frame[2]=previous[:]; frame[3]=True; previous=[frame[1]]
            pending=s[4:].strip().strip('()') or 'Нет'
        elif s == 'endif':
            if not stack or stack[-1][0]!='if': raise ValueError('endif без if')
            frame=stack.pop(); previous += frame[2] if frame[3] else [frame[1]]; pending=''; node('exclusiveGateway')
        elif s.startswith('while '):
            m=re.fullmatch(r'while\s*\((.*?)\)(?:\s*is\s*\((.*?)\))?',s)
            if not m: raise ValueError('Ожидается while (условие) is (Да)')
            ident=node('exclusiveGateway',m[1]); stack.append(['while',ident]); pending=m[2] or 'Да'
        elif s.startswith('endwhile'):
            if not stack or stack[-1][0]!='while': raise ValueError('endwhile без while')
            frame=stack.pop()
            for source in previous: edges.append((source,frame[1],''))
            previous=[frame[1]]; pending=s[len('endwhile'):].strip().strip('()') or 'Нет'
        elif s=='fork':
            ident=node('parallelGateway'); stack.append(['fork',ident,[]])
        elif s=='fork again':
            if not stack or stack[-1][0]!='fork': raise ValueError('fork again без fork')
            stack[-1][2]+=previous; previous=[stack[-1][1]]
        elif s=='end fork':
            if not stack or stack[-1][0]!='fork': raise ValueError('end fork без fork')
            previous+=stack.pop()[2]; node('parallelGateway')
        else: raise ValueError(f'Строка {line_no}: неподдерживаемая команда «{s}». Используйте синтаксис из примера.')
    if stack: raise ValueError('Не закрыт блок if / while / fork')
    if not nodes: raise ValueError('Код не содержит действий. Действие записывается так: :Название;')
    for ident,kind,label,_ in nodes: sub(proc,'bpmn:'+kind,id=ident,name=label)
    for i,(a,b,label) in enumerate(edges): sub(proc,'bpmn:sequenceFlow',id=f'Flow_{i}',sourceRef=a,targetRef=b,name=label)
    diagram=sub(root,'bpmndi:BPMNDiagram',id='Diagram_1')
    if lanes:
        coll=sub(root,'bpmn:collaboration',id='Collaboration_1'); sub(coll,'bpmn:participant',id='Pool_1',name='Процесс',processRef='Process_1')
        plane=sub(diagram,'bpmndi:BPMNPlane',id='Plane_1',bpmnElement='Collaboration_1')
        lane_set=sub(proc,'bpmn:laneSet',id='LaneSet_1')
        if any(not n[3] for n in nodes): lanes.insert(0,'')
        width=max(700,len(nodes)*165+110)
        sh=sub(plane,'bpmndi:BPMNShape',id='Pool_di',bpmnElement='Pool_1',isHorizontal='true'); sub(sh,'dc:Bounds',x=40,y=40,width=width,height=len(lanes)*220)
        for i,l in enumerate(lanes):
            ln=sub(lane_set,'bpmn:lane',id=f'Lane_{i}',name=l)
            for n in nodes:
                if n[3]==l: sub(ln,'bpmn:flowNodeRef').text=n[0]
            sh=sub(plane,'bpmndi:BPMNShape',id=f'Lane_di_{i}',bpmnElement=f'Lane_{i}',isHorizontal='true'); sub(sh,'dc:Bounds',x=70,y=40+i*220,width=width-30,height=220)
    else: plane=sub(diagram,'bpmndi:BPMNPlane',id='Plane_1',bpmnElement='Process_1')
    positions={}
    for i,(ident,kind,label,l) in enumerate(nodes):
        w,h=(100,80) if kind=='task' else ((50,50) if 'Gateway' in kind else (36,36))
        x=140+i*165; y=120+(lanes.index(l)*220 if lanes else 0)
        positions[ident]=(x,y,w,h)
        sh=sub(plane,'bpmndi:BPMNShape',id=ident+'_di',bpmnElement=ident); sub(sh,'dc:Bounds',x=x,y=y,width=w,height=h)
        if kind!='task' and label:
            lab=sub(sh,'bpmndi:BPMNLabel'); sub(lab,'dc:Bounds',x=x-30,y=y+h+8,width=110,height=40)
    for i,(a,b,label) in enumerate(edges):
        x,y,w,h=positions[a]; X,Y,W,H=positions[b]
        edge=sub(plane,'bpmndi:BPMNEdge',id=f'Flow_di_{i}',bpmnElement=f'Flow_{i}')
        pts=[(x+w,y+h/2), (X,Y+H/2)]
        if abs(Y-y)>10 or X<x: pts=[pts[0],(x+w+24,y+h/2),(x+w+24,Y-30),(X-20,Y-30),(X-20,Y+H/2),pts[-1]]
        for px,py in pts: sub(edge,'di:waypoint',x=px,y=py)
        if label:
            lab=sub(edge,'bpmndi:BPMNLabel'); sub(lab,'dc:Bounds',x=x+w+5,y=y-20,width=80,height=20)
    from layout import arrange
    return arrange(ET.tostring(root, encoding='unicode',xml_declaration=True))
