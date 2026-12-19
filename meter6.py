from datetime import datetime
import ctypes as ct, json, sqlite3, re, sys
from pathlib import Path
from urllib.parse import unquote
from functools import lru_cache
home=Path.home()/'.codex'
def query(file,sql,args):
    with __import__('contextlib').closing(sqlite3.connect((home/file).as_uri()+'?mode=ro',uri=True,timeout=.1)) as db:
        return db.execute(sql,args).fetchall()
def setting(key):
    rows=query('.codex-global-state.sqlite','select value from settings where key=?',(key,))
    if len(rows)==1: return json.loads(rows[0][0])
def active():
    db=home/'.codex-global-state.sqlite'
    wal=db.with_name(db.name+'-wal')
    return route_for(db.stat().st_mtime_ns,wal.stat().st_mtime_ns if wal.exists() else 0)
@lru_cache(1)
def route_for(modified,wal_time):
    state=setting('desktop-last-route-v1') or {}
    route=state if isinstance(state,str) else state.get('route','')
    m=re.match(r'^/local/([^/?#]+)',route)
    if m:
        key=unquote(m[1])
        return (setting('client-thread-bindings-v1') or {}).get(key) if key.startswith('client-') else key
@lru_cache(32)
def usage(path,size,stamp):
    with path.open('rb') as f:
        end=size
        tail=b''
        while end:
            n=min(end,65536)
            end-=n
            f.seek(end)
            lines=(f.read(n)+tail).split(b'\n')
            tail=lines.pop(0)[:32768] if end else b''
            for line in reversed(lines):
                if b'"token_count"' not in line: continue
                try:
                    event=json.loads(line)
                    p=event['payload']
                    if event['type']!='event_msg' or p['type']!='token_count': continue
                    info=p['info']
                    used=info['last_token_usage']['total_tokens']
                    limit=info['model_context_window']
                    if used>=0 and limit>0: return used,limit,info["last_token_usage"],event.get("timestamp")
                except (ValueError,KeyError,TypeError): pass
@lru_cache(1)
def metadata(key,bucket):
    rows=query('state_5.sqlite','select rollout_path,model,reasoning_effort from threads where id=?',(key,))
    return rows[0] if rows else None
def read():
    import time
    key=active()
    if not key:return None,None
    row=metadata(key,int(time.monotonic()/10))
    if not row:
        metadata.cache_clear()
        return key,None
    path=Path(row[0])
    s=path.stat()
    d=usage(path,s.st_size,s.st_mtime_ns)
    return key, d+row[1:] if d else None
def label(data):
    return f'{100*data[0]/data[1]:.1f}%' if data else '—'
@lru_cache(1)
def catalog(stamp):
    models=json.loads((home/'models_cache.json').read_bytes())['models']
    return {x['slug']:(x.get('max_context_window'),x.get('effective_context_window_percent'),x.get('context_window')) for x in models}
def ceiling(model):
    try:
        raw,pct,_=catalog((home/'models_cache.json').stat().st_mtime_ns)[model]
        if isinstance(raw,int) and raw>0 and 0<pct<=100:return raw,int(raw*pct//100)
    except (OSError,KeyError,ValueError,TypeError):pass
    return None,None
def steps(model):
    if not ceiling(model)[0]:return {}
    top,pct,base=catalog((home/'models_cache.json').stat().st_mtime_ns)[model]
    if not isinstance(base,int) or not 0<base<=top:return {}
    unit=10**max(0,len(str(max(1,(top-base)//6)))-1)
    levels=[base]+[round((base+(top-base)*i/6)/unit)*unit for i in range(1,6)]+[top]
    return {n:int(n*pct//100) for n in levels if base<=n<=top}
def apply_window(model,target):
    import tomllib, tempfile
    path=home/'config.toml'
    raw=path.read_bytes()
    old=tomllib.loads(raw.decode('utf-8-sig'))
    maximum,_=ceiling(model)
    if not maximum or old.get('model')!=model:
        raise ValueError('当前模型与默认模型不一致，未修改配置。')
    if target not in steps(model):raise ValueError('档位已变化，请重新打开设置。')
    if old.get('model_context_window')==target:
        return '已是所选档位。请在新会话核对生效值。'
    text=raw.decode('utf-8-sig')
    line=f'model_context_window = {target}'
    if 'model_context_window' in old:
        text,n=re.subn(r'(?m)^([ \t]*model_context_window[ \t]*=[ \t]*)[0-9_]+',lambda m:m[1]+str(target),text,count=1)
        if not n:raise ValueError('无法安全更新该配置格式。')
    else:
        text=line+('\r\n' if '\r\n' in text else '\n')+text
    if tomllib.loads(text)!=dict(old,model_context_window=target):raise ValueError('配置校验失败。')
    new=text.encode('utf-8-sig' if raw.startswith(b'\xef\xbb\xbf') else 'utf8')
    if path.is_symlink():raise ValueError('请直接编辑链接指向的配置。')
    backup=home/('config.before-context-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.toml')
    with backup.open('xb') as f:f.write(raw)
    with tempfile.NamedTemporaryFile(dir=home,delete=False) as f:
        temp=Path(f.name)
        f.write(new)
    try:
        if path.read_bytes()!=raw:raise ValueError('配置已变化，请重试。')
        temp.replace(path)
    finally:temp.unlink(missing_ok=True)
    return '已备份并更新默认窗口。请在新会话核对生效值。'

def host():
    u=ct.windll.user32
    h=fallback=0
    while True:
        h=u.FindWindowExW(0,h,'Chrome_WidgetWin_1','ChatGPT')
        if not h:return fallback
        if shown(h):return h
        if u.IsWindowVisible(h):fallback=h
def shown(h):
    u=ct.windll.user32
    return bool(h and u.IsWindowVisible(h) and not u.IsIconic(h))
history={}
def scan(key):
    db='thread_history_1.sqlite'
    try:
        rows=query(db,'select next_rollout_ordinal from thread_history_projection_state where thread_id=?',(key,))
        if not rows:return
        end=rows[0][0]
        start,n=history.get(key,(0,0))
        if end<start:start,n=0,0
        if end!=start:
            n+=query(db,"select count(*) from thread_items indexed by idx_thread_items_page where thread_id=? and rollout_ordinal>=? and rollout_ordinal<? and item_type='contextCompaction'",(key,start,end))[0][0]
        history[key]=(end,n)
    except sqlite3.Error:pass
def run():
    import tkinter as tk
    u=ct.windll.user32
    kernel=ct.windll.kernel32
    isolated=Path(sys.executable).parent.name=='ContextFloat-InstallTest'
    kernel.CreateMutexW(None,False,'Local\\CodexContextFloat.Single'+('.Test' if isolated else ''))
    if kernel.GetLastError()==183:return
    u.SetProcessDPIAware()
    root=tk.Tk()
    root.withdraw()
    root.overrideredirect(True)
    root.attributes('-topmost',True)
    root.title('Codex 上下文')
    bg='#111c2a'
    c=tk.Canvas(root,width=286,height=138,bg=bg,highlightthickness=0)
    c.pack()
    def field(x,y,text='',size=13,color='#aac0d4',anchor='w',weight='normal'):
        return c.create_text(x,y,text=text,anchor=anchor,font=('Microsoft YaHei UI',-size,weight),fill=color)
    field(15,21,'上下文',15,'#eff6ff',weight='bold')
    field(71,22,'TOKENS',11)
    percent=field(271,20,size=21,anchor='e',weight='bold')
    c.create_line(18,42,268,42,width=6,capstyle='round',fill='#286052')
    bar=c.create_line(18,42,18,42,width=6,capstyle='round')
    caption=field(15,63,'已用 / 总量')
    count=field(271,63,size=15,color='#f5f9ff',anchor='e',weight='bold')
    c.create_line(16,79,270,79,fill='#263648')
    modeltext=field(15,95,size=12)
    remain=field(271,95,size=13,anchor='e')
    compact=field(15,119,size=12,color='#92dbcd')
    moment=field(271,119,size=12,anchor='e')
    pos=(Path(sys.executable) if getattr(sys,'frozen',False) else Path(__file__)).with_name('position.json')
    x,y=root.winfo_screenwidth()-328,100
    try:
        a,b=json.loads(pos.read_text())
        if u.MonitorFromPoint(ct.wintypes.POINT(a+80,b+22),0):x,y=min(a,root.winfo_screenwidth()-286) if 0<=a<root.winfo_screenwidth() else a,min(b,root.winfo_screenheight()-138) if 0<=b<root.winfo_screenheight() else b
    except Exception:pass
    root.geometry(f'286x138+{x}+{y}')
    root.update_idletasks()
    hwnd=u.GetParent(root.winfo_id())
    u.SetWindowLongW(hwnd,-20,u.GetWindowLongW(hwnd,-20)|0x08000080)
    gdi=ct.windll.gdi32
    region=gdi.CreateRoundRectRgn(0,0,287,139,24,24)
    if not u.SetWindowRgn(hwnd,region,True):gdi.DeleteObject(region)
    menu=tk.Menu(root,tearoff=False)
    for i in range(5):menu.add_command(label='—',state='disabled')
    import threading
    from tkinter import ttk
    worker=None
    nextscan=0
    config=pos.with_name('limits.json')
    try:limits=json.loads(config.read_text())
    except Exception:limits={}
    current=[None,None,None]
    dialog=None
    def configure(reset=False):
        nonlocal previous,dialog
        key,actual,model=current
        if not key:return
        if dialog and dialog.winfo_exists():dialog.destroy()
        def save(value):
            nonlocal previous
            if value is None:limits.pop(key,None)
            else:limits[key]=value
            config.write_text(json.dumps(limits))
            previous=None
            refresh()
        if reset:return save(None)
        if not actual:return
        win=dialog=tk.Toplevel(root)
        win.title('设置上下文总量')
        win.attributes('-topmost',True)
        win.resizable(False,False)
        win.configure(bg=bg)
        def line(text,color='#bed0df',size=10):
            w=tk.Label(win,text=text,fg=color,bg=bg,font=('Microsoft YaHei UI',size))
            w.pack(anchor='w',padx=18,pady=5)
            return w
        line(f'当前对话上限   {actual:,} Token','#62e1c2',12)
        raw,peak=ceiling(model)
        import tomllib
        from tkinter import messagebox
        try:
            cfg=tomllib.loads((home/'config.toml').read_text(encoding='utf-8-sig'))
            levels=steps(model) if cfg.get('model')==model else {}
        except (OSError,ValueError,KeyError):cfg={};levels={}
        if peak:line(f'模型最大窗口  {raw:,}  ·  预计可用  {peak:,}')
        else:line('未找到模型上限，按当前记录统计')
        chosen=cfg.get('model_context_window')
        line(('全局配置  '+(f'{chosen:,}' if chosen else '模型默认')+'  ·  新会话核对生效值') if levels else '无法匹配默认模型，仅可调整显示')
        line('选择显示预警或全局窗口')
        opts=[None]+[actual*r//100 for r in (90,80,75,50)]
        names=[f'自动跟随上限  ·  {actual:,}（推荐）']+[f'{n:,}   ·   预留 {r}%' for n,r in zip(opts[1:],(10,20,25,50))]
        names=['仅显示  ·  '+v for v in names]+['仅显示  ·  自定义…']
        windows=list(levels)
        for n in windows:
            mark='（默认值）' if n==windows[0] else '（最高）' if n==raw else ''
            names.append(f'全局窗口  ·  {n:,}  →  可用约 {levels[n]:,}'+mark)
        def target():
            i=box.current()-len(opts)-1
            return windows[i] if i>=0 else None
        box=ttk.Combobox(win,values=names,state='readonly',width=43,height=14,font=('Microsoft YaHei UI',10))
        box.pack(padx=20,pady=4,fill='x')
        old=limits.get(key)
        box.current(opts.index(old) if old in opts else len(opts))
        entry=ttk.Entry(win,font=('Segoe UI',11))
        entry.insert(0,str(old or actual))
        entry.pack(padx=20,pady=4,fill='x')
        hint=line('仅改变显示和预警，模型容量保持不变。')
        def select(event=None):
            custom=box.current()==len(opts)
            entry.configure(state='normal')
            if not custom:
                entry.delete(0,'end')
                if target():
                    entry.insert(0,f'预计有效容量  {levels[target()]:,} Token')
                    entry.configure(state='readonly')
                    hint.configure(text='调整全局配置，写入前自动备份。',fg='#ffca70')
                    return
                entry.insert(0,f'{opts[box.current()] or actual:,}')
                entry.configure(state='readonly')
            else:
                entry.focus_set()
                entry.selection_range(0,'end')
            hint.configure(text='仅改变显示和预警，模型容量保持不变。',fg='#bed0df')
        def apply(event=None):
            if current!=[key,actual,model]:
                win.destroy()
                return
            if target():
                n=target()
                if not messagebox.askyesno('调整全局窗口',f'将 Codex 全局窗口设为 {n:,} Token，预计可用 {levels[n]:,}。\n影响其他会话，保留本对话的显示预警设置。继续吗？',parent=win):return
                try:result=apply_window(model,n)
                except (ValueError,OSError) as e:
                    messagebox.showerror('未完成',str(e),parent=win)
                    return
                messagebox.showinfo('窗口配置',result,parent=win)
                win.destroy()
                return
            if box.current()==len(opts):
                try:v=int(entry.get().replace(',',''))
                except ValueError:v=0
                if not 1<=v<=actual:
                    hint.configure(text=f'请输入 1 到 {actual:,} 之间的整数',fg='#ff9788')
                    return
            else:v=opts[box.current()]
            win.destroy()
            save(v)
        box.bind('<<ComboboxSelected>>',select)
        select()
        buttons=tk.Frame(win,bg=bg)
        buttons.pack(anchor='e',padx=20,pady=12)
        ttk.Button(buttons,text='取消',command=win.destroy).pack(side='left',padx=8)
        ttk.Button(buttons,text='应用',command=apply).pack(side='left')
        win.bind('<Return>',apply)
        win.bind('<Escape>',lambda e:win.destroy())
        win.update_idletasks()
        x=max(0,min(root.winfo_rootx(),win.winfo_screenwidth()-win.winfo_reqwidth()-20))
        y=max(40,min(root.winfo_rooty()+18,win.winfo_screenheight()-win.winfo_reqheight()-90))
        win.geometry(f'+{x}+{y}')
    menu.add_separator()
    menu.add_command(label='设置上下文总量…',command=configure)
    menu.add_command(label='恢复自动容量',command=lambda:configure(True))
    menu.add_separator()
    import subprocess
    from tkinter import messagebox
    helper=pos.with_name('FollowChatGPT.exe')
    follow=tk.BooleanVar()
    source=[] if getattr(sys,'frozen',False) else [str(Path(sys.executable).with_name('pythonw.exe')),str(Path(__file__).resolve())]
    def option(mode):
        cmd=[str(helper),mode]+(source if mode=='/enable' else [])
        return subprocess.run(cmd,creationflags=subprocess.CREATE_NO_WINDOW,timeout=5).returncode
    def update_option():
        try:status=option('/status')
        except (OSError,subprocess.TimeoutExpired):status=2
        follow.set(status==0)
        menu.entryconfigure(9,state='normal' if status in (0,1) else 'disabled')
    def toggle():
        try:
            enable=follow.get()
            if option('/enable' if enable else '/disable')!=0:
                raise OSError('无法更新当前用户的启动项。')
            if enable:
                subprocess.Popen([str(helper),*source],creationflags=subprocess.CREATE_NO_WINDOW)
        except (OSError,subprocess.TimeoutExpired) as err:
            update_option()
            messagebox.showerror('联动启动失败',str(err),parent=root)
    menu.add_checkbutton(label='随 ChatGPT 启动',variable=follow,command=toggle)
    menu.configure(postcommand=update_option)
    menu.add_command(label='退出悬浮窗',command=root.destroy)
    previous=None
    def refresh():
        nonlocal previous,worker,nextscan
        key=None
        try:
            key,data=read()
            detail=(key or '未识别对话')[-8:]+'   '+(f'{data[0]:,} / {data[1]:,} tokens' if data else '暂无用量')
        except Exception:
            data=None
            detail='暂时无法读取本地记录'
        current[:]=[key,data[1] if data else None,data[4] if data else None]
        raw,peak=ceiling(current[2]) if data else (None,None)
        if peak:detail+=f'   ·   预计最高 {peak:,}'
        menu.entryconfigure(6,state='normal' if data else 'disabled',label=(f'设置上下文总量…   当前 {data[1]:,}'+('  ✓ 已达上限' if peak and data[1]>=peak else '')) if data else '等待容量数据…')
        if key and (key not in history or time.monotonic()>=nextscan) and (not worker or not worker.is_alive()):
            nextscan=time.monotonic()+6
            worker=threading.Thread(target=scan,args=(key,),daemon=True)
            worker.start()
        num=history.get(key,(0,'—'))[1]
        if previous==(detail,data,num):return
        previous=(detail,data,num)
        if key in limits and data:
            data=(data[0],min(data[1],limits[key]),*data[2:])
        c.itemconfig(compact,text=f'已压缩 {num} 次')
        c.itemconfig(caption,text='已用 / 自定义' if key in limits else '已用 / 总量')
        ratio=data[0]/data[1] if data else 0
        color='#ff857b' if ratio>=.9 else '#ffca70' if ratio>=.7 else '#62e1c2'
        c.itemconfig(percent,text=label(data),fill=color)
        c.coords(bar,18,42,18+250*min(1,ratio),42)
        c.itemconfig(bar,fill=color,state='normal' if ratio else 'hidden')
        values=['已用 / 容量 (Token)','—','剩余 (Token)','—','模型 / 推理强度','—','上次输入 / 输出','—','输入缓存占比','—']
        if data:
            used,limit,t,stamp,model,eff=data
            inp=t.get('input_tokens') or 0
            cached=t.get('cached_input_tokens')
            cache=f'{cached/inp:.1%}' if inp and cached is not None else '—'
            strength={'high':'高','medium':'中','low':'低','xhigh':'极高'}.get(eff,eff or '—')
            try: tm=datetime.fromisoformat(stamp.replace('Z','+00:00')).astimezone().strftime('%m-%d %H:%M')
            except Exception: tm='—'
            values[1::2]=[f'{used:,} / {limit:,}',f'{max(0,limit-used):,}',f'{model or "—"} / {strength}',f"{inp:,} / {t.get('output_tokens',0):,}",cache+'   ·   '+tm]
            values[8]='缓存占比 / 记录时间'
        c.itemconfig(moment,text='更新  '+tm if data else '等待记录')
        c.itemconfig(count,text=values[1])
        c.itemconfig(remain,text='剩余  '+values[3],fill=color)
        name=values[5]
        c.itemconfig(modeltext,text=name)
        while len(name)>3 and c.bbox(modeltext)[2]+6>c.bbox(remain)[0]:
            name=name[:-1]
            c.itemconfig(modeltext,text=name+'…')
        for i,v in enumerate([detail,values[5],'上次输入 / 输出    '+values[7],'输入缓存占比    '+values[9].split('   ')[0],'记录时间    '+(tm if data else '—')]):
            menu.entryconfigure(i,label=v)
    def move(e):
        u.SetWindowPos(hwnd,0,e.x_root-c.dx,e.y_root-c.dy,0,0,21)
    def start(e):c.dx,c.dy=e.x,e.y
    c.bind('<Button-1>',start)
    c.bind('<B1-Motion>',move)
    c.bind('<ButtonRelease-1>',lambda e:pos.write_text(json.dumps([root.winfo_x(),root.winfo_y()])))
    c.bind('<Button-3>',lambda e:menu.tk_popup(e.x_root,e.y_root))
    c.bind('<Double-Button-1>',lambda e:root.destroy())
    import time
    visible=False
    due=0
    missing=0
    def sync():
        nonlocal visible,due,missing
        h=host()
        missing=0 if h else missing+1
        if missing>=6:
            root.destroy()
            return
        show=shown(h)
        if show and (not visible or time.monotonic()>=due):
            refresh()
            due=time.monotonic()+1.1
        if show!=visible:
            if show:root.deiconify()
            else:
                if dialog and dialog.winfo_exists():dialog.destroy()
                root.withdraw()
            visible=show
        root.after(300 if show else 500,sync)
    sync()
    root.mainloop()
if __name__=='__main__':
    import ctypes.wintypes
    if '--check' in sys.argv:
        import tkinter
        tkinter.Tcl()
        read()
        sys.exit(0)
    else:run()

