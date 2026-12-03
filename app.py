import os, math, sqlite3, json, csv, io, secrets
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash, abort, session, Response
from dotenv import load_dotenv
from database import init_db, get_db_connection
from weather import get_weather
from pmcs import INTERVALS, checklist
load_dotenv()
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ['SECRET_KEY']
init_db()
TYPES = ['HMMWV','LMTV','HEMTT','Crane','Other']
STATUSES = ['Not assessed','FMC','NMC']
CONDITIONS = ['Not assessed','Serviceable','Unserviceable']
# Illustrative training templates, not official military inventories or procedures.
BII = {'M1151':['Jack','Lug wrench','Wheel chock'], 'M1078':['Wheel chock','Tool bag','Warning triangle'], 'M977':['Wheel chock','Tool bag','Fire extinguisher']}
CHECKS = {'M1151':['Exterior condition','Cab condition','Tire condition'], 'M1078':['Exterior condition','Cargo area condition','Tire condition'], 'M977':['Exterior condition','Cargo area condition','Visible fluid leaks']}
@app.context_processor
def globals_for_templates():
    if 'csrf' not in session: session['csrf'] = secrets.token_hex(24)
    return dict(csrf=session['csrf'], types=TYPES, statuses=STATUSES, conditions=CONDITIONS)
@app.before_request
def protect_post():
    if request.method == 'POST' and (not session.get('csrf') or not secrets.compare_digest(session['csrf'],request.form.get('csrf',''))): abort(400)

def rows(sql, args=()):
    db=get_db_connection()
    try: return db.execute(sql,args).fetchall()
    finally: db.close()
def write(sql,args=()):
    db=get_db_connection()
    try:
        with db: return db.execute(sql,args).lastrowid
    finally: db.close()
def vehicle_or_404(id):
    result=rows('SELECT * FROM equipment WHERE id=?',(id,))
    if not result: abort(404)
    return result[0]
def fleet(): return rows('SELECT * FROM equipment ORDER BY bumper_number')
def stats():
    vehicles=fleet(); total=len(vehicles); fmc=sum(v['status']=='FMC' for v in vehicles); nmc=sum(v['status']=='NMC' for v in vehicles)
    return dict(total=total,fmc=fmc,nmc=nmc,unknown=total-fmc-nmc,readiness=round(100*fmc/total,1) if total else 0)
@app.route('/')
def dashboard(): return render_template('dashboard.html',vehicles=fleet(),stats=stats())
@app.route('/weather')
def weather(): return render_template('weather.html',weather=get_weather())
@app.route('/equipment')
def equipment(): return render_template('equipment.html',vehicles=fleet())
@app.route('/equipment/add',methods=['GET','POST'])
@app.route('/equipment/<int:id>/edit',methods=['GET','POST'])
def edit_equipment(id=None):
    v=vehicle_or_404(id) if id is not None else {}
    if request.method=='POST':
        v=request.form
        try:
            bumper=v.get('bumper_number','').strip().upper(); model=v.get('model','').strip().upper(); kind=v.get('vehicle_type'); status=v.get('status'); mileage=int(v.get('mileage') or 0); hours=float(v.get('operating_hours') or 0)
            if not bumper or not model or kind not in TYPES or status not in STATUSES or not 0<=mileage<=2147483647 or not math.isfinite(hours) or hours<0: raise ValueError
            values=(bumper,kind,model,v.get('nsn','').strip(),v.get('serial_number','').strip(),mileage,hours,status)
            if id is None: id=write('INSERT INTO equipment(bumper_number,vehicle_type,model,nsn,serial_number,mileage,operating_hours,status) VALUES(?,?,?,?,?,?,?,?)',values)
            else: write('UPDATE equipment SET bumper_number=?,vehicle_type=?,model=?,nsn=?,serial_number=?,mileage=?,operating_hours=?,status=? WHERE id=?',values+(id,))
            flash('Equipment saved successfully.','success'); return redirect(url_for('equipment'))
        except ValueError: flash('Check required fields and non-negative numeric values.','error')
        except sqlite3.IntegrityError: flash('Bumper number already exists.','error')
    return render_template('edit.html',v=v,editing=id is not None)
@app.route('/equipment/<int:id>')
def profile(id):
    v=vehicle_or_404(id)
    inspections=[dict(r,results=json.loads(r['results'])) for r in rows('SELECT * FROM inspections WHERE equipment_id=? ORDER BY id DESC',(id,))]
    return render_template('profile.html',v=v,bii=rows('SELECT * FROM bii WHERE equipment_id=? ORDER BY item',(id,)),checks=CHECKS.get(v['model'],['Exterior condition','Visible damage','General condition']),inspections=inspections,jobs=rows('SELECT * FROM maintenance WHERE equipment_id=? ORDER BY id DESC',(id,)))
@app.route('/equipment/<int:id>/bii/template',methods=['POST'])
def bii_template(id):
    v=vehicle_or_404(id)
    for item in BII.get(v['model'],['Tool bag','Warning triangle']): write('INSERT OR IGNORE INTO bii(equipment_id,item,required) VALUES(?,?,1)',(id,item))
    flash('Sample inventory loaded; existing counts preserved.','success'); return redirect(url_for('profile',id=id)+'#bii')
@app.route('/equipment/<int:id>/bii',methods=['POST'])
def bii_save(id):
    vehicle_or_404(id)
    try:
        item=request.form.get('item','').strip(); required=int(request.form.get('required','')); on_hand=int(request.form.get('on_hand','')); condition=request.form.get('condition')
        if not item or not 0<=required<=100000 or not 0<=on_hand<=100000 or condition not in CONDITIONS: raise ValueError
        write('INSERT INTO bii(equipment_id,item,required,on_hand,condition) VALUES(?,?,?,?,?) ON CONFLICT(equipment_id,item) DO UPDATE SET required=excluded.required,on_hand=excluded.on_hand,condition=excluded.condition',(id,item,required,on_hand,condition)); flash('Inventory saved.','success')
    except ValueError: flash('Invalid inventory values.','error')
    return redirect(url_for('profile',id=id)+'#bii')
@app.route('/equipment/<int:id>/pmcs',methods=['GET','POST'])
def pmcs_save(id):
    v=vehicle_or_404(id)
    interval=request.form.get('interval','Before') if request.method=='POST' else request.args.get('interval','Before')
    if interval not in INTERVALS: abort(400)
    checks=checklist(v['model'],interval)
    if request.method=='POST':
        inspector=request.form.get('inspector','').strip()
        entries=[]
        for i,c in enumerate(checks):
            entries.append(dict(c,result=request.form.get(f'check_{i}',''),note=request.form.get(f'note_{i}','').strip(),fault=request.form.get(f'fault_{i}')=='1'))
        if not checks or not inspector or any(e['result'] not in ['Pass','Fail','N/A'] or ((e['result']=='Fail' or e['fault']) and not e['note']) for e in entries):
            flash('Enter inspector, all results, and notes for failures or requested faults.','error')
        else:
            db=get_db_connection()
            try:
                with db:
                    inspection_id=db.execute('INSERT INTO inspections(equipment_id,inspector,results,notes) VALUES(?,?,?,?)',(id,inspector,json.dumps({'interval':interval,'model':v['model'],'items':entries}),request.form.get('notes',''))).lastrowid
                    for e in entries:
                        if e['fault']:
                            db.execute('INSERT INTO maintenance(equipment_id,description) VALUES(?,?)',(id,f"PMCS #{inspection_id} | {interval} | {e['name']}: {e['note']}"))
            finally: db.close()
            flash('Inspection saved. Selected faults created. Review readiness manually.','success')
            return redirect(url_for('pmcs_save',id=id,interval=interval))
    inspections=[dict(r,results=json.loads(r['results'])) for r in rows('SELECT * FROM inspections WHERE equipment_id=? ORDER BY id DESC',(id,))]
    return render_template('pmcs.html',v=v,interval=interval,intervals=INTERVALS,checks=checks,inspections=inspections)
@app.route('/equipment/<int:id>/maintenance',methods=['POST'])
def maintenance_add(id):
    vehicle_or_404(id); description=request.form.get('description','').strip(); due=request.form.get('due_date','')
    try:
        if not description: raise ValueError
        if due: date.fromisoformat(due)
        write('INSERT INTO maintenance(equipment_id,description,due_date) VALUES(?,?,?)',(id,description,due)); flash('Maintenance task added.','success')
    except ValueError: flash('Enter a description and valid date.','error')
    return redirect(url_for('profile',id=id)+'#maintenance')
@app.route('/maintenance/<int:job>/resolve',methods=['POST'])
def resolve(job):
    result=rows('SELECT * FROM maintenance WHERE id=?',(job,))
    if not result: abort(404)
    note=request.form.get('resolution','').strip()
    if note: write("UPDATE maintenance SET status='Resolved',resolution=? WHERE id=? AND status='Open'",(note,job)); flash('Maintenance task resolved.','success')
    else: flash('Enter a resolution note.','error')
    return redirect(url_for('profile',id=result[0]['equipment_id'])+'#maintenance')
@app.route('/section/<name>')
def section(name):
    if name not in ['bii','pmcs','maintenance']: abort(404)
    return render_template('section.html',name=name,vehicles=fleet())
@app.route('/reports')
def reports():
    return render_template('reports.html',stats=stats(),shortages=rows('SELECT e.bumper_number,b.item,b.required,b.on_hand,b.required-b.on_hand AS shortage FROM bii b JOIN equipment e ON e.id=b.equipment_id WHERE b.required>b.on_hand ORDER BY e.bumper_number'),jobs=rows("SELECT e.bumper_number,m.* FROM maintenance m JOIN equipment e ON e.id=m.equipment_id WHERE m.status='Open' ORDER BY m.due_date"))
@app.route('/reports/export')
def export():
    out=io.StringIO(); writer=csv.writer(out); fields=['bumper_number','vehicle_type','model','nsn','serial_number','mileage','operating_hours','status']; writer.writerow(fields)
    for v in fleet(): writer.writerow([("'"+x if isinstance(x,str) and x.lstrip().startswith(('=','+','-','@')) else x) for x in (v[f] for f in fields)])
    return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=motorpool-equipment.csv'})
if __name__=='__main__': app.run(port=int(os.getenv('PORT','8980')),debug=os.getenv('FLASK_DEBUG')=='1')
