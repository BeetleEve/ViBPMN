"""Explicit BPMN extensions for PlantUML text. No external renderer needed."""
import shlex
import xml.etree.ElementTree as ET
from layout import NS, arrange

TASKS = {'task':'task', 'user':'userTask','service':'serviceTask','manual':'manualTask',
         'send':'sendTask','receive':'receiveTask','script':'scriptTask','rule':'businessRuleTask',
         'subprocess':'subProcess','call':'callActivity'}
GATEWAYS = {'exclusive':'exclusiveGateway','parallel':'parallelGateway',
            'inclusive':'inclusiveGateway','event':'eventBasedGateway','complex':'complexGateway'}
EVENTS = {
    'start': ('none','message','timer','conditional','signal'),
    'catch': ('message','timer','conditional','link','signal'),
    'throw': ('none','message','escalation','link','compensation','signal'),
    'end': ('none','message','escalation','error','compensation','signal','terminate'),
    'boundary': ('message','timer','conditional','signal','error','escalation','compensation'),
}
DEFINITIONS={'message':'message','timer':'timer','conditional':'conditional','link':'link',
             'signal':'signal','error':'error','escalation':'escalation',
             'compensation':'compensate','terminate':'terminate'}

def convert_explicit(code):
    for k,v in NS.items(): ET.register_namespace(k,v)
    root=ET.Element('{'+NS['bpmn']+'}definitions',id='Definitions_code',targetNamespace='https://vibpmn.local')
    def add(parent,tag,**attrs):
        prefix,name=tag.split(':')
        return ET.SubElement(parent,'{'+NS[prefix]+'}'+name,{k:str(v) for k,v in attrs.items()})
    coll=add(root,'bpmn:collaboration',id='Collaboration_code')
    diagram=add(root,'bpmndi:BPMNDiagram',id='Diagram_code')
    plane=add(diagram,'bpmndi:BPMNPlane',id='Plane_code',bpmnElement='Collaboration_code')
    used={'Definitions_code','Collaboration_code','Diagram_code','Plane_code'}
    objects={}; owners={}; kinds={}; pending=[]; proc=None; lane=None; lane_set=None
    def reserve(ident):
        if not ident or not ident[0].isalpha() or any(not(c.isalnum() or c in '_-.') for c in ident): raise ValueError('Идентификатор должен начинаться с буквы и содержать буквы, цифры, _ или -.')
        if ident in used: raise ValueError('Повторный идентификатор: '+ident)
        used.add(ident)
    def shape(ident,w,h,label=True):
        sh=add(plane,'bpmndi:BPMNShape',id=ident+'_di',bpmnElement=ident)
        add(sh,'dc:Bounds',x=140,y=120,width=w,height=h)
        if label:
            lab=add(sh,'bpmndi:BPMNLabel');add(lab,'dc:Bounds',x=140,y=180,width=130,height=48)
        return sh
    def register(ident,obj,kind,w,h,label=True):
        objects[ident]=obj;owners[ident]=proc.get('id');kinds[ident]=kind
        sh=shape(ident,w,h,label)
        if lane is not None:
            lane_index=list(lane_set).index(lane)
            sh.find('dc:Bounds',NS).set('y',str(100+lane_index*240))
        if lane is not None and kind not in ('store','data','annotation','boundary'):
            add(lane,'bpmn:flowNodeRef').text=ident
        elif lane is not None:
            # Artifacts have no lane flowNodeRef in BPMN; layout uses their initial y.
            objects[ident].set('name',obj.get('name',''))
    def event_definition(obj,event_type,value):
        if event_type=='none': return
        definition=add(obj,'bpmn:'+DEFINITIONS[event_type]+'EventDefinition',id=obj.get('id')+'_definition')
        if event_type=='timer':
            prop='timeDuration' if value.startswith('P') else ('timeCycle' if value.startswith('R') else 'timeDate')
            add(definition,'bpmn:'+prop).text=value or 'PT24H'
        elif event_type=='conditional': add(definition,'bpmn:condition').text=value or 'condition'
        elif event_type=='link': definition.set('name',value or obj.get('name') or 'Link')
        elif event_type in ('message','signal','error','escalation'):
            ref=obj.get('id')+'_payload'
            add(root,'bpmn:'+event_type,id=ref,name=value or obj.get('name',''))
            definition.set(event_type+'Ref',ref)
    for line_no,raw in enumerate(code.splitlines(),1):
        s=raw.strip()
        if not s or s.startswith(("'",'@','title ')): continue
        try:
            if s.startswith('|') and s.endswith('|'):
                if proc is None: raise ValueError('Сначала объявите process')
                name=s.strip('|'); lane=next((l for l in lane_set if l.get('name')==name),None)
                if lane is None:
                    ident=proc.get('id')+'_lane_'+str(len(lane_set));reserve(ident)
                    lane=add(lane_set,'bpmn:lane',id=ident,name=name)
                    sh=shape(ident,900,240,False);sh.set('isHorizontal','true')
                    sh.find('dc:Bounds',NS).set('y',str(40+(len(lane_set)-1)*240))
                continue
            t=shlex.split(s); cmd=t.pop(0)
            if cmd=='process':
                ident,name=t;reserve(ident);proc=add(root,'bpmn:process',id=ident,name=name,isExecutable='false')
                pool=ident+'_pool';reserve(pool);add(coll,'bpmn:participant',id=pool,name=name,processRef=ident)
                shape(pool,1000,300,False).set('isHorizontal','true')
                lane_set=add(proc,'bpmn:laneSet',id=ident+'_lanes');lane=None
            elif cmd in ('flow','read','write','message','association'):
                if len(t) not in (3,4) or t[1]!='->': raise ValueError('Связь: '+cmd+' source -> target "подпись"')
                pending.append((line_no,cmd,t[0],t[2],t[3] if len(t)==4 else ''))
            else:
                if proc is None: raise ValueError('Сначала объявите process ID "Название"')
                if cmd=='task':
                    typ,ident,name=t;reserve(ident)
                    if typ not in TASKS: raise ValueError('Неизвестный тип задачи: '+typ)
                    obj=add(proc,'bpmn:'+TASKS[typ],id=ident,name=name)
                    if typ=='script': add(obj,'bpmn:script').text='// script'
                    register(ident,obj,typ,120,80,False)
                    if typ=='subprocess': shapesub=plane[-1];shapesub.set('isExpanded','false')
                elif cmd=='gateway':
                    typ,ident,name=t;reserve(ident)
                    if typ not in GATEWAYS: raise ValueError('Неизвестный шлюз: '+typ)
                    register(ident,add(proc,'bpmn:'+GATEWAYS[typ],id=ident,name=name),typ,50,50)
                elif cmd=='event':
                    phase,typ,ident,name,*rest=t;reserve(ident)
                    if phase not in ('start','catch','throw','end') or typ not in EVENTS[phase]: raise ValueError('Недопустимый тип события: '+phase+' '+typ)
                    tag={'start':'startEvent','catch':'intermediateCatchEvent','throw':'intermediateThrowEvent','end':'endEvent'}[phase]
                    obj=add(proc,'bpmn:'+tag,id=ident,name=name);event_definition(obj,typ,rest[0] if rest else '')
                    register(ident,obj,phase,36,36)
                elif cmd=='boundary':
                    typ,ident,on,host,name,*rest=t;reserve(ident)
                    if on!='on' or typ not in EVENTS['boundary']: raise ValueError('boundary timer ID on TASK "Название" "PT24H"')
                    cancel='false' if rest and rest[-1]=='noninterrupting' else 'true'
                    if cancel=='false' and typ in ('error','compensation'): raise ValueError('error и compensation должны быть прерывающими')
                    value=rest[0] if rest and rest[0]!='noninterrupting' else ''
                    obj=add(proc,'bpmn:boundaryEvent',id=ident,name=name,attachedToRef=host,cancelActivity=cancel)
                    event_definition(obj,typ,value);register(ident,obj,'boundary',36,36)
                elif cmd in ('store','data','annotation'):
                    ident,name=t;reserve(ident)
                    if cmd=='store':
                        store=ident+'_definition';reserve(store);add(root,'bpmn:dataStore',id=store,name=name)
                        obj=add(proc,'bpmn:dataStoreReference',id=ident,name=name,dataStoreRef=store)
                    elif cmd=='data':
                        data=ident+'_definition';reserve(data);add(proc,'bpmn:dataObject',id=data,name=name)
                        obj=add(proc,'bpmn:dataObjectReference',id=ident,name=name,dataObjectRef=data)
                    else:
                        obj=add(proc,'bpmn:textAnnotation',id=ident);add(obj,'bpmn:text').text=name
                    register(ident,obj,cmd,50 if cmd!='annotation' else 150,50 if cmd!='annotation' else 60,cmd!='annotation')
                else: raise ValueError('Неизвестная команда: '+cmd)
        except (ValueError,KeyError,IndexError) as e: raise ValueError(f'Строка {line_no}: {e}') from e
    if not objects: raise ValueError('В коде нет элементов')
    processes={p.get('id'):p for p in root.findall('bpmn:process',NS)}
    for ident,obj in objects.items():
        if kinds[ident]=='boundary':
            host=obj.get('attachedToRef')
            if host not in objects or kinds[host] not in TASKS or owners[host]!=owners[ident]: raise ValueError('Граничное событие '+ident+': нужна задача из того же процесса')
    for no,cmd,a,b,name in pending:
        if a not in objects or b not in objects: raise ValueError(f'Строка {no}: неизвестный элемент {a if a not in objects else b}')
        ident='Connection_'+str(no);reserve(ident);owner=processes[owners[a]]
        if cmd=='message':
            if owners[a]==owners[b]: raise ValueError(f'Строка {no}: message соединяет разные процессы (пулы)')
            obj=add(coll,'bpmn:messageFlow',id=ident,sourceRef=a,targetRef=b,name=name)
        else:
            if owners[a]!=owners[b]: raise ValueError(f'Строка {no}: между процессами используйте message')
            if cmd in ('read','write'):
                data_id,task_id=(a,b) if cmd=='read' else (b,a)
                if kinds[data_id] not in ('store','data') or kinds[task_id] not in TASKS: raise ValueError(f'Строка {no}: read — данные -> задача; write — задача -> данные')
                task=objects[task_id]
                spec=task.find('bpmn:ioSpecification',NS)
                if spec is None:
                    spec=add(task,'bpmn:ioSpecification',id=task_id+'_io')
                    add(spec,'bpmn:inputSet',id=task_id+'_inputs');add(spec,'bpmn:outputSet',id=task_id+'_outputs')
                direction='Input' if cmd=='read' else 'Output';ioid=ident+'_io'
                data=add(spec,'bpmn:data'+direction,id=ioid,name=name)
                spec.remove(data);spec.insert(0,data)
                add(spec.find('bpmn:'+direction.lower()+'Set',NS),'bpmn:data'+direction+'Refs').text=ioid
                obj=add(task,'bpmn:data'+direction+'Association',id=ident)
                add(obj,'bpmn:sourceRef').text=a if cmd=='read' else ioid
                add(obj,'bpmn:targetRef').text=ioid if cmd=='read' else b
            elif cmd=='association': obj=add(owner,'bpmn:association',id=ident,sourceRef=a,targetRef=b,associationDirection='One')
            else:
                if kinds[a] in ('store','data','annotation','end') or kinds[b] in ('store','data','annotation','start','boundary'): raise ValueError(f'Строка {no}: эти элементы нельзя соединять через flow')
                obj=add(owner,'bpmn:sequenceFlow',id=ident,sourceRef=a,targetRef=b,name=name)
        edge=add(plane,'bpmndi:BPMNEdge',id=ident+'_di',bpmnElement=ident)
        add(edge,'di:waypoint',x=100,y=100);add(edge,'di:waypoint',x=200,y=100)
    # Event-based gateways may lead only to catches or receive tasks.
    for ident in objects:
        if kinds[ident]=='event':
            for _,cmd,a,b,_ in pending:
                if cmd=='flow' and a==ident and kinds[b] not in ('catch','receive'): raise ValueError('После событийного шлюза нужны catch-события или receive-задачи')
    all_ids=[e.get('id') for e in root.iter() if e.get('id')]
    if len(all_ids)!=len(set(all_ids)): raise ValueError('Идентификатор совпал со служебным ID. Выберите другое имя элемента.')
    return arrange(ET.tostring(root,encoding='unicode',xml_declaration=True))
