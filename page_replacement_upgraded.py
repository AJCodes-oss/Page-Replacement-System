"""
PT 101 - Platform Technologies: Final Project
Topic 3: Page Replacement Simulator (FIFO, LRU, Optimal) - Graphical User Interface
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import re
from typing import List, Dict, Tuple


# ==============================================================================
# CORE SIMULATION ALGORITHMS (FIFO, LRU, OPTIMAL)
# ==============================================================================

def simulate_fifo(pages: List[int], capacity: int) -> Dict:
    """Simulates First-In, First-Out (FIFO) Page Replacement."""
    frames: List[int] = []
    pointer = 0
    trace = []
    hits = 0
    faults = 0

    for page in pages:
        if page in frames:
            status = "HIT"
            hits += 1
            replaced = "-"
        else:
            status = "FAULT"
            faults += 1
            if len(frames) < capacity:
                frames.append(page)
                replaced = "None (Empty Slot)"
            else:
                replaced = str(frames[pointer])
                frames[pointer] = page
                pointer = (pointer + 1) % capacity

        snapshot = [str(f) for f in frames] + ["-"] * (capacity - len(frames))
        trace.append((page, snapshot, status, replaced))

    return _build_results("FIFO (First-In, First-Out)", pages, capacity, frames, trace, hits, faults)


def simulate_lru(pages: List[int], capacity: int) -> Dict:
    """Simulates Least Recently Used (LRU) Page Replacement."""
    frames: List[int] = []
    last_used: Dict[int, int] = {}
    trace = []
    hits = 0
    faults = 0

    for i, page in enumerate(pages):
        if page in frames:
            status = "HIT"
            hits += 1
            replaced = "-"
        else:
            status = "FAULT"
            faults += 1
            if len(frames) < capacity:
                frames.append(page)
                replaced = "None (Empty Slot)"
            else:
                lru_page = min(frames, key=lambda p: last_used[p])
                lru_index = frames.index(lru_page)
                replaced = str(lru_page)
                frames[lru_index] = page

        last_used[page] = i
        snapshot = [str(f) for f in frames] + ["-"] * (capacity - len(frames))
        trace.append((page, snapshot, status, replaced))

    return _build_results("LRU (Least Recently Used)", pages, capacity, frames, trace, hits, faults)


def simulate_optimal(pages: List[int], capacity: int) -> Dict:
    """Simulates Optimal Page Replacement (OPT)."""
    frames: List[int] = []
    trace = []
    hits = 0
    faults = 0

    for i, page in enumerate(pages):
        if page in frames:
            status = "HIT"
            hits += 1
            replaced = "-"
        else:
            status = "FAULT"
            faults += 1
            if len(frames) < capacity:
                frames.append(page)
                replaced = "None (Empty Slot)"
            else:
                farthest_use = -1
                victim_page = frames[0]

                for f_page in frames:
                    try:
                        next_use = pages[i + 1:].index(f_page)
                    except ValueError:
                        victim_page = f_page
                        break

                    if next_use > farthest_use:
                        farthest_use = next_use
                        victim_page = f_page

                victim_index = frames.index(victim_page)
                replaced = str(victim_page)
                frames[victim_index] = page

        snapshot = [str(f) for f in frames] + ["-"] * (capacity - len(frames))
        trace.append((page, snapshot, status, replaced))

    return _build_results("Optimal (OPT)", pages, capacity, frames, trace, hits, faults)


def _build_results(
    name: str,
    pages: List[int],
    capacity: int,
    final_frames: List[int],
    trace: List[Tuple[int, List[str], str, str]],
    hits: int,
    faults: int,
) -> Dict:
    """Packages simulation output into a clean dictionary."""
    total = len(pages)
    hit_ratio = (hits / total) * 100 if total > 0 else 0.0
    fault_ratio = (faults / total) * 100 if total > 0 else 0.0

    return {
        "name": name,
        "capacity": capacity,
        "total_refs": total,
        "trace": trace,
        "final_frames": [str(f) for f in final_frames] + ["-"] * (capacity - len(final_frames)),
        "hits": hits,
        "faults": faults,
        "hit_ratio": hit_ratio,
        "fault_ratio": fault_ratio,
    }


# ==============================================================================
# GRAPHICAL USER INTERFACE (TKINTER)
# ==============================================================================

ALGORITHMS = {'FIFO': simulate_fifo, 'LRU': simulate_lru, 'Optimal': simulate_optimal}
PRESETS = {
    'TC1 - Standard': ('7 0 1 2 0 3 0 4 2 3 0 3 2', 3),
    'TC2 - All Unique': ('1 2 3 4 5 6', 4),
    'TC3 - High Locality': ('4 5 4 5 4 5 4 5', 3),
    'TC4 - Belady (4 frames)': ('1 2 3 4 1 2 5 1 2 3 4 5', 4),
    'TC5 - Single Frame': ('2 2 5 3 3 2', 1),
}
INFO = {
    'FIFO': 'First-In, First-Out: evicts the earliest loaded page. Hits do not change insertion order.',
    'LRU': 'Least Recently Used: evicts the page accessed least recently. Every hit updates recency.',
    'Optimal': 'Optimal: evicts the page whose next use is farthest away, or never occurs. Requires future knowledge; a theoretical benchmark.',
}
RED, DARK, BG, GREEN = '#9D172B', '#651021', '#F6F3F3', '#16734B'


def parse_inputs(raw, frame_text):
    tokens = raw.replace(',', ' ').split()
    if not tokens:
        raise ValueError('Enter at least one page reference.')
    if len(tokens) > 500:
        raise ValueError('Use at most 500 page references per simulation.')
    if any(not re.fullmatch(r'[0-9]{1,9}', t) for t in tokens):
        raise ValueError('Use non-negative whole numbers (up to 9 digits), separated by spaces or commas.')
    try:
        capacity = int(frame_text)
    except ValueError:
        raise ValueError('Frame count must be a whole number from 1 to 20.')
    if not 1 <= capacity <= 20:
        raise ValueError('Frame count must be from 1 to 20.')
    return list(map(int, tokens)), capacity


def explain(algo, pages, trace, i):
    page, frames, status, victim = trace[i]
    if status == 'HIT':
        return f'Page {page} is already in memory. No replacement.' + (' Its last-used time is updated.' if algo == 'LRU' else '')
    if victim == 'None (Empty Slot)':
        return f'Page {page} is absent. Load it into an empty frame; no eviction is needed.'
    if algo == 'FIFO':
        reason = 'it was loaded earliest among the resident pages'
    elif algo == 'LRU':
        last = max(j for j in range(i) if pages[j] == int(victim)) + 1
        reason = f'its last access (step {last}) is the oldest among resident pages'
    else:
        future = next((j+1 for j in range(i+1, len(pages)) if pages[j] == int(victim)), None)
        reason = 'it is never requested again (first such frame wins ties)' if future is None else f'its next access at step {future} is farthest in the future'
    return f'Page {page} is absent and memory is full. Replace page {victim} because {reason}.'


class PageReplacementApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('PT 101 | Page Replacement Simulator')
        self.geometry('1120x760')
        self.minsize(850, 620)
        self.configure(bg=BG)
        self.results = {}; self.pages = []; self.step = -1; self.timer = None
        self.active = 'FIFO'; self.rendering = False
        style = ttk.Style(self); style.theme_use('clam')
        style.configure('TFrame', background=BG)
        style.configure('TLabel', background=BG, foreground='#292329', font=('Segoe UI', 10))
        style.configure('TButton', padding=6, font=('Segoe UI', 10))
        style.configure('Accent.TButton', background=RED, foreground='white')
        style.map('Accent.TButton', background=[('active', DARK)])
        style.configure('Treeview', rowheight=25, font=('Segoe UI', 10))
        style.configure('Treeview.Heading', font=('Segoe UI', 10, 'bold'))
        style.configure('TNotebook.Tab', padding=(12, 7))
        style.configure('TRadiobutton', background=BG)
        header = tk.Frame(self, bg=DARK, padx=18, pady=12); header.pack(fill='x')
        tk.Label(header, text='PAGE REPLACEMENT SIMULATOR', bg=DARK, fg='white', font=('Segoe UI', 19, 'bold')).pack(anchor='w')
        tk.Label(header, text='BATANGAS STATE UNIVERSITY  |  PT 101  |  BSIT 2110', bg=DARK, fg='#F5CDD3', font=('Segoe UI', 10)).pack(anchor='w')
        controls = ttk.Frame(self, padding=12); controls.pack(fill='x'); controls.columnconfigure(0, weight=1)
        self.ref_var = tk.StringVar(value=PRESETS['TC1 - Standard'][0]); self.frames_var = tk.StringVar(value='3'); self.algo_var = tk.StringVar(value='FIFO')
        ttk.Label(controls, text='Page-reference string (spaces or commas)').grid(row=0,column=0,sticky='w')
        ttk.Label(controls, text='Frames (1–20)').grid(row=0,column=1,sticky='w',padx=8)
        entry = ttk.Entry(controls,textvariable=self.ref_var); entry.grid(row=1,column=0,sticky='ew'); entry.bind('<Return>',lambda e:self.run_simulation())
        spin=ttk.Spinbox(controls,from_=1,to=20,width=8,textvariable=self.frames_var); spin.grid(row=1,column=1,padx=8); spin.bind('<Return>',lambda e:self.run_simulation())
        radios=ttk.Frame(controls); radios.grid(row=1,column=2)
        for a in ALGORITHMS: ttk.Radiobutton(radios,text=a,value=a,variable=self.algo_var,command=self.run_simulation).pack(side='left',padx=3)
        actions=ttk.Frame(controls); actions.grid(row=2,column=0,columnspan=3,sticky='ew',pady=(8,0))
        for label,cmd in [('Run Simulation',self.run_simulation),('Compare All',self.compare),('Clear',self.clear),('Export CSV',self.export)]:
            ttk.Button(actions,text=label,command=cmd,style='Accent.TButton' if label=='Run Simulation' else 'TButton').pack(side='left',padx=(0,5))
        self.preset=ttk.Combobox(actions,values=list(PRESETS),state='readonly',width=25); self.preset.pack(side='right'); self.preset.set('TC1 - Standard'); self.preset.bind('<<ComboboxSelected>>',self.load_preset)
        self.summary=tk.StringVar(); ttk.Label(self,textvariable=self.summary,font=('Segoe UI',12,'bold'),foreground=RED,padding=(14,4)).pack(fill='x')
        self.note=ttk.Notebook(self); self.note.pack(fill='both',expand=True,padx=12,pady=(4,10))
        self.trace_tab=ttk.Frame(self.note,padding=8); self.comp_tab=ttk.Frame(self.note,padding=8); self.belady_tab=ttk.Frame(self.note,padding=12); self.info_tab=ttk.Frame(self.note,padding=15)
        for tab,name in [(self.trace_tab,'Simulation & Trace'),(self.comp_tab,'Comparison'),(self.belady_tab,"Belady’s Anomaly"),(self.info_tab,'Algorithm Guide')]: self.note.add(tab,text=name)
        bar=ttk.Frame(self.trace_tab); bar.pack(fill='x')
        for label,cmd in [('First',lambda:self.go(0)),('Previous',lambda:self.go(self.step-1)),('Next',lambda:self.go(self.step+1)),('Play',self.play),('Pause',self.pause),('Last',lambda:self.go(len(self.pages)-1))]: ttk.Button(bar,text=label,command=cmd).pack(side='left',padx=2)
        self.step_label=ttk.Label(bar); self.step_label.pack(side='right')
        self.memory=tk.Canvas(self.trace_tab,height=78,bg='white',highlightthickness=0); self.memory.pack(fill='x',pady=(5,0)); self.memory.bind('<Configure>',lambda e:self.draw_memory())
        self.explanation=tk.Label(self.trace_tab,text='',bg=BG,fg=DARK,anchor='w',justify='left',font=('Segoe UI',10),height=2); self.explanation.pack(fill='x'); self.explanation.bind('<Configure>',lambda e:self.explanation.configure(wraplength=max(100,e.width-10)))
        self.trace=self.table(self.trace_tab); self.trace.bind('<<TreeviewSelect>>',self.select_row)
        self.comp=self.table(self.comp_tab,height=4,expand=False)
        self.chart=tk.Canvas(self.comp_tab,bg='white',highlightthickness=0,height=200); self.chart.pack(fill='both',expand=True,pady=8); self.chart.bind('<Configure>',lambda e:self.draw_chart())
        self.belady_text=tk.StringVar(); ttk.Label(self.belady_tab,text='FIFO: more frames can cause more faults',font=('Segoe UI',16,'bold')).pack(anchor='w')
        ttk.Label(self.belady_tab,text='Reference string: '+PRESETS['TC4 - Belady (4 frames)'][0]).pack(anchor='w',pady=8)
        ttk.Button(self.belady_tab,text='Run 3 vs 4 frames',command=self.belady).pack(anchor='w')
        ttk.Label(self.belady_tab,textvariable=self.belady_text,font=('Segoe UI',12),justify='left').pack(anchor='w',pady=12)
        for n in (3,4): ttk.Button(self.belady_tab,text=f'Open FIFO trace with {n} frames',command=lambda n=n:self.open_belady(n)).pack(anchor='w',pady=3)
        for a,desc in INFO.items():
            ttk.Label(self.info_tab,text=a,font=('Segoe UI',15,'bold'),foreground=RED).pack(anchor='w',pady=(8,2)); ttk.Label(self.info_tab,text=desc,wraplength=750,justify='left').pack(anchor='w')
        ttk.Label(self.info_tab,text='HIT: requested page is resident. FAULT: page must be loaded.\nHit % = hits / references × 100. Fault % = faults / references × 100.\nThis educational simulator does not change actual operating-system memory.',justify='left').pack(anchor='w',pady=20)
        self.status=tk.StringVar(value='Ready'); ttk.Label(self,textvariable=self.status,padding=(12,3)).pack(fill='x')
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.run_simulation(); self.belady()

    def table(self,parent,height=8,expand=True):
        f=ttk.Frame(parent); f.pack(fill='both',expand=expand); f.columnconfigure(0,weight=1); f.rowconfigure(0,weight=1)
        t=ttk.Treeview(f,show='headings',height=height,selectmode='browse'); t.grid(row=0,column=0,sticky='nsew')
        y=ttk.Scrollbar(f,orient='vertical',command=t.yview); y.grid(row=0,column=1,sticky='ns'); x=ttk.Scrollbar(f,orient='horizontal',command=t.xview); x.grid(row=1,column=0,sticky='ew'); t.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        for tag,color in [('HIT','#E0F4E8'),('FAULT','#FBE4E7'),('BEST','#E0F4E8')]: t.tag_configure(tag,background=color)
        return t

    def columns(self,t,cols,widths):
        t.delete(*t.get_children()); t['columns']=cols
        for c,w in zip(cols,widths): t.heading(c,text=c); t.column(c,width=w,minwidth=45,stretch=False,anchor='center')

    def run_simulation(self):
        self.pause()
        try: pages,cap=parse_inputs(self.ref_var.get(),self.frames_var.get())
        except ValueError as e: self.status.set('Invalid input; previous results retained.'); messagebox.showerror('Invalid input',str(e),parent=self); return False
        self.pages=pages; self.active=self.algo_var.get(); self.results={a:f(pages,cap) for a,f in ALGORITHMS.items()}; r=self.results[self.active]
        self.summary.set(f'{self.active}  |  {len(pages)} references  |  {r["hits"]} hits ({r["hit_ratio"]:.2f}%)  |  {r["faults"]} faults ({r["fault_ratio"]:.2f}%)')
        self.columns(self.trace,['Step','Page']+[f'F{i+1}' for i in range(cap)]+['Status','Replaced'],[60,75]+[70]*cap+[85,150])
        for i,(p,s,st,v) in enumerate(r['trace']): self.trace.insert('','end',iid=str(i),values=[i+1,p]+s+[st,v],tags=(st,))
        self.columns(self.comp,['Algorithm','Refs','Hits','Faults','Hit %','Fault %','Final frames'],[115,65,65,65,85,85,max(180,cap*35)])
        best=min(x['faults'] for x in self.results.values())
        for a,x in self.results.items(): self.comp.insert('','end',values=[a,len(pages),x['hits'],x['faults'],f'{x["hit_ratio"]:.2f}',f'{x["fault_ratio"]:.2f}',' | '.join(x['final_frames'])],tags=('BEST',) if x['faults']==best else ())
        self.step=0; self.go(0); self.draw_chart(); self.note.select(self.trace_tab); self.status.set(f'Computed {len(pages)} references with {cap} frames. Summary shows full-run totals.'); return True

    def go(self,i):
        if not self.results: return
        self.step=max(0,min(i,len(self.pages)-1)); iid=str(self.step)
        if self.trace.selection()!=(iid,): self.trace.selection_set(iid)
        self.trace.see(iid); self.draw_memory()

    def select_row(self,event=None):
        sel=self.trace.selection()
        if sel and self.results and int(sel[0])!=self.step: self.pause(); self.go(int(sel[0]))

    def draw_memory(self):
        c=self.memory; c.delete('all')
        if not self.results: self.step_label.config(text='No simulation'); self.explanation.config(text='Enter inputs and run a simulation.'); return
        r=self.results[self.active]; p,s,st,v=r['trace'][self.step]; prev=r['trace'][self.step-1][1] if self.step else ['-']*len(s)
        w=max(c.winfo_width(),100); cols=min(len(s),10); cell=(w-12)/cols; rows=(len(s)+cols-1)//cols; c.config(height=rows*66+6)
        for i,val in enumerate(s):
            x=6+(i%cols)*cell; y=4+(i//cols)*66; changed=val!=prev[i]; hit=st=='HIT' and val==str(p)
            c.create_rectangle(x+2,y,x+cell-2,y+60,fill='#FBE4E7' if changed else '#E0F4E8' if hit else '#F4F4F4',outline=RED if changed else GREEN if hit else '#CCCCCC')
            c.create_text(x+cell/2,y+13,text=f'Frame {i+1}',font=('Segoe UI',9)); c.create_text(x+cell/2,y+37,text=val,font=('Segoe UI',max(8,min(17,int(cell/ max(2,len(val))*1.4))), 'bold'))
        self.step_label.config(text=f'Step {self.step+1} / {len(self.pages)}'); self.explanation.config(text=f'{st}  |  '+explain(self.active,self.pages,r['trace'],self.step))

    def play(self):
        self.pause()
        if not self.results: return
        if self.step==len(self.pages)-1: self.go(0)
        self.timer=self.after(650,self.tick)

    def tick(self):
        self.timer=None
        if self.results and self.step<len(self.pages)-1:
            self.go(self.step+1)
            if self.step<len(self.pages)-1: self.timer=self.after(650,self.tick)

    def pause(self):
        if self.timer is not None: self.after_cancel(self.timer); self.timer=None

    def compare(self):
        if self.run_simulation(): self.note.select(self.comp_tab)

    def draw_chart(self):
        c=self.chart; c.delete('all')
        if not self.results: return
        w=max(c.winfo_width(),300); h=max(c.winfo_height(),180); span=max(100,w-220)
        c.create_text(15,15,text='Full-run comparison: green = hits, red = faults',anchor='w',font=('Segoe UI',11,'bold'))
        for i,(a,r) in enumerate(self.results.items()):
            y=40+i*(h-45)/3; mid=100+span*r['hits']/r['total_refs']; end=100+span
            c.create_text(12,y+12,text=a,anchor='w'); c.create_rectangle(100,y,mid,y+25,fill=GREEN,outline=''); c.create_rectangle(mid,y,end,y+25,fill=RED,outline=''); c.create_text(end+8,y+12,text=f'{r["hits"]} H / {r["faults"]} F',anchor='w')

    def belady(self):
        pages=list(map(int,PRESETS['TC4 - Belady (4 frames)'][0].split())); a=simulate_fifo(pages,3); b=simulate_fifo(pages,4)
        self.belady_text.set(f'3 frames: {a["faults"]} faults, {a["hits"]} hits\n4 frames: {b["faults"]} faults, {b["hits"]} hits\nIncrease: {b["faults"]-a["faults"]} fault(s). FIFO can exhibit Belady’s anomaly.')

    def open_belady(self,n):
        self.ref_var.set(PRESETS['TC4 - Belady (4 frames)'][0]); self.frames_var.set(str(n)); self.algo_var.set('FIFO'); self.preset.set(''); self.run_simulation()

    def load_preset(self,event=None):
        refs,n=PRESETS[self.preset.get()]; self.ref_var.set(refs); self.frames_var.set(str(n)); self.run_simulation()

    def clear(self):
        self.pause(); self.results={}; self.pages=[]; self.step=-1; self.active='FIFO'; self.algo_var.set('FIFO'); self.ref_var.set(''); self.frames_var.set('3'); self.preset.set(''); self.summary.set('No simulation results'); self.trace.delete(*self.trace.get_children()); self.comp.delete(*self.comp.get_children()); self.draw_memory(); self.draw_chart(); self.status.set('Cleared'); self.note.select(self.trace_tab)

    def export(self):
        if not self.results: messagebox.showinfo('Export','Run a simulation first.',parent=self); return
        path=filedialog.asksaveasfilename(parent=self,defaultextension='.csv',filetypes=[('CSV file','*.csv')],initialfile='page_replacement_results.csv')
        if not path: return
        try:
            with open(path,'w',newline='',encoding='utf-8-sig') as f:
                writer=csv.writer(f); cap=self.results[self.active]['capacity']; writer.writerow(['Reference string',' '.join(map(str,self.pages))]); writer.writerow(['Frames',cap]); writer.writerow(['Algorithm','References','Hits','Faults','Hit %','Fault %','Final frames'])
                for a,r in self.results.items(): writer.writerow([a,r['total_refs'],r['hits'],r['faults'],f'{r["hit_ratio"]:.2f}',f'{r["fault_ratio"]:.2f}',' | '.join(r['final_frames'])])
                writer.writerow([]); writer.writerow(['Algorithm','Step','Page']+[f'Frame {i+1}' for i in range(cap)]+['Status','Replaced','Explanation'])
                for a,r in self.results.items():
                    for i,(p,s,st,v) in enumerate(r['trace']): writer.writerow([a,i+1,p]+s+[st,v,explain(a,self.pages,r['trace'],i)])
        except OSError as e: messagebox.showerror('Export failed',str(e),parent=self); return
        self.status.set('Exported full results for all three algorithms.'); messagebox.showinfo('Export complete',path,parent=self)

    def close(self): self.pause(); self.destroy()


if __name__ == '__main__':
    PageReplacementApp().mainloop()
