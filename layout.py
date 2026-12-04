"""Lane-aware layered layout and obstacle-avoiding orthogonal BPMN routing."""
import heapq
import math
import xml.etree.ElementTree as ET

NS = {'bpmn':'http://www.omg.org/spec/BPMN/20100524/MODEL',
      'bpmndi':'http://www.omg.org/spec/BPMN/20100524/DI',
      'dc':'http://www.omg.org/spec/DD/20100524/DC',
      'di':'http://www.omg.org/spec/DD/20100524/DI'}

def arrange(xml):
    root = ET.fromstring(xml)
    for key, uri in NS.items(): ET.register_namespace(key, uri)
    shapes = {s.get('bpmnElement'):s for s in root.findall('.//bpmndi:BPMNShape',NS)}
    def bounds(ident, x,y,w,h):
        sh=shapes[ident]; b=sh.find('dc:Bounds',NS)
        b.attrib.update(x=str(x),y=str(y),width=str(w),height=str(h))
    for process in root.findall('bpmn:process',NS):
        flows=process.findall('bpmn:sequenceFlow',NS)
        ids={f.get(k) for f in flows for k in ('sourceRef','targetRef')}
        ids.update(e.get('id') for e in process if e.tag.rsplit('}',1)[-1].endswith(('Event','task','Task','Gateway')))
        nodes=[e for e in process if e.get('id') in ids and e.get('id') in shapes]
        if not nodes: continue
        order={e.get('id'):i for i,e in enumerate(nodes)}
        incoming={i:[] for i in order}
        for f in flows:
            a,b=f.get('sourceRef'),f.get('targetRef')
            if a in order and b in order and order[a]<order[b]: incoming[b].append(a)
        ranks={}
        lanes=process.findall('.//bpmn:lane',NS)
        membership={ref.text:l.get('id') for l in lanes for ref in l.findall('bpmn:flowNodeRef',NS)}
        lane_ids=[l.get('id') for l in lanes] or ['default']
        if any(membership.get(i,'default') not in lane_ids for i in order): lane_ids.append('default')
        rows={}; occupied=set(); maxrow={l:0 for l in lane_ids}
        for ident in order:
            ranks[ident]=max((ranks[p]+1 for p in incoming[ident]),default=0)
            lane=membership.get(ident,'default'); preferred=rows[incoming[ident][0]] if incoming[ident] else 0
            row=preferred
            while (lane,ranks[ident],row) in occupied: row+=1
            rows[ident]=row; occupied.add((lane,ranks[ident],row)); maxrow[lane]=max(maxrow[lane],row)
        lane_y={}; lane_h={}; y=40
        for lane in lane_ids:
            lane_y[lane]=y; lane_h[lane]=240+maxrow[lane]*180; y+=lane_h[lane]
        width=max(700,(max(ranks.values())+1)*240+160)
        for lane in lanes:
            ident=lane.get('id')
            if ident in shapes: bounds(ident,70,lane_y[ident],width-30,lane_h[ident])
        for participant in root.findall('.//bpmn:participant',NS):
            if participant.get('processRef')==process.get('id') and participant.get('id') in shapes:
                bounds(participant.get('id'),40,40,width,y-40)
        boxes={}
        for e in nodes:
            ident=e.get('id'); old=shapes[ident].find('dc:Bounds',NS)
            w,h=float(old.get('width')),float(old.get('height'))
            cx=180+ranks[ident]*240; cy=lane_y[membership.get(ident,'default')]+100+rows[ident]*180
            boxes[ident]=(cx-w/2,cy-h/2,w,h); bounds(ident,*boxes[ident])
            label=shapes[ident].find('bpmndi:BPMNLabel/dc:Bounds',NS)
            if label is not None: label.attrib.update(x=str(cx-65),y=str(cy+h/2+12),width='130',height='48')
        obstacles=[(x-18,y-18,x+w+18,y+h+18) for x,y,w,h in boxes.values()]
        # Include gateway/event captions in routing obstacles.
        for ident in boxes:
            lab=shapes[ident].find('bpmndi:BPMNLabel/dc:Bounds',NS)
            if lab is not None:
                x,y,w,h=(float(lab.get(k)) for k in ('x','y','width','height'))
                obstacles.append((x-5,y-5,x+w+5,y+h+5))
        paths=[]; pending_labels=[]
        edge_di={e.get('bpmnElement'):e for e in root.findall('.//bpmndi:BPMNEdge',NS)}
        for f in flows:
            a,b=f.get('sourceRef'),f.get('targetRef')
            if a not in boxes or b not in boxes or f.get('id') not in edge_di: continue
            x,y,w,h=boxes[a]; X,Y,W,H=boxes[b]
            if ranks[b]>ranks[a]:
                start=(x+w,y+h/2); end=(X,Y+H/2); p=(start[0]+22,start[1]); q=(end[0]-22,end[1])
            else:
                start=(x+w/2,y); end=(X+W/2,Y); p=(start[0],start[1]-26); q=(end[0],end[1]-26)
            route=_route(p,q,obstacles,paths)
            points=_simplify([start]+route+[end]); paths.append(points)
            edge=edge_di[f.get('id')]
            for child in list(edge): edge.remove(child)
            for px,py in points: ET.SubElement(edge,'{'+NS['di']+'}waypoint',x=str(px),y=str(py))
            if f.get('name'): pending_labels.append((edge,points))
        for edge,points in pending_labels:
            lx,ly=_label_position(points,paths,obstacles)
            obstacles.append((lx-6,ly-6,lx+86,ly+28))
            lab=ET.SubElement(edge,'{'+NS['bpmndi']+'}BPMNLabel')
            ET.SubElement(lab,'{'+NS['dc']+'}Bounds',x=str(lx),y=str(ly),width='80',height='22')
    return ET.tostring(root,encoding='unicode',xml_declaration=True)

def _simplify(points):
    out=[]
    for p in points:
        if out and out[-1]==p: continue
        while len(out)>1 and ((out[-2][0]==out[-1][0]==p[0]) or (out[-2][1]==out[-1][1]==p[1])): out.pop()
        out.append(p)
    return out

def _route(start,end,obstacles,paths):
    xs={start[0],end[0]}; ys={start[1],end[1]}
    for l,t,r,b in obstacles:
        xs.update((l-8,r+8)); ys.update((t-8,b+8))
    xs=sorted(xs); ys=sorted(ys)
    source=(xs.index(start[0]),ys.index(start[1]),0)
    target=(xs.index(end[0]),ys.index(end[1]))
    def blocked(a,b):
        for l,t,r,bt in obstacles:
            if a[1]==b[1] and t<a[1]<bt and max(a[0],b[0])>l and min(a[0],b[0])<r: return True
            if a[0]==b[0] and l<a[0]<r and max(a[1],b[1])>t and min(a[1],b[1])<bt: return True
        return False
    heap=[(0,0,source)]; costs={source:0}; parent={}
    while heap:
        _,cost,state=heapq.heappop(heap)
        if cost!=costs[state]: continue
        i,j,d=state
        if (i,j)==target:
            result=[]
            while True:
                result.append((xs[state[0]],ys[state[1]]))
                if state==source: return list(reversed(result))
                state=parent[state]
        for ni,nj,nd in ((i-1,j,1),(i+1,j,1),(i,j-1,2),(i,j+1,2)):
            if not (0<=ni<len(xs) and 0<=nj<len(ys)): continue
            a=(xs[i],ys[j]); b=(xs[ni],ys[nj])
            if blocked(a,b): continue
            overlap=0
            for path in paths:
                for u,v in zip(path,path[1:]):
                    if nd==1 and u[1]==v[1]==a[1] and min(max(u[0],v[0]),max(a[0],b[0]))>max(min(u[0],v[0]),min(a[0],b[0])): overlap+=120
                    if nd==2 and u[0]==v[0]==a[0] and min(max(u[1],v[1]),max(a[1],b[1]))>max(min(u[1],v[1]),min(a[1],b[1])): overlap+=120
            new=cost+abs(a[0]-b[0])+abs(a[1]-b[1])+(35 if d and nd!=d else 0)+overlap
            nxt=(ni,nj,nd)
            if new<costs.get(nxt,math.inf):
                costs[nxt]=new; parent[nxt]=state
                heapq.heappush(heap,(new+abs(b[0]-end[0])+abs(b[1]-end[1]),new,nxt))
    raise ValueError('Не удалось проложить связь: недостаточно свободного места около элемента.')


def _label_position(points,paths,obstacles):
    segments=sorted(zip(points,points[1:]),key=lambda ab:-(abs(ab[0][0]-ab[1][0])+abs(ab[0][1]-ab[1][1])))
    for a,b in segments:
        for ratio in (.5,.3,.7):
            x=a[0]+(b[0]-a[0])*ratio; y=a[1]+(b[1]-a[1])*ratio
            candidates=[(x-40,y-32),(x-40,y+12)] if a[1]==b[1] else [(x+12,y-11),(x-92,y-11)]
            for lx,ly in candidates:
                r,bt=lx+80,ly+22
                if any(lx<rr and r>l and ly<bb and bt>t for l,t,rr,bb in obstacles): continue
                collision=False
                for path in paths:
                    for u,v in zip(path,path[1:]):
                        if u[1]==v[1] and ly-3<u[1]<bt+3 and max(u[0],v[0])>lx-3 and min(u[0],v[0])<r+3: collision=True
                        if u[0]==v[0] and lx-3<u[0]<r+3 and max(u[1],v[1])>ly-3 and min(u[1],v[1])<bt+3: collision=True
                if not collision: return lx,ly
    return points[0][0]+12,points[0][1]-36
