from __future__ import annotations
import csv, io, json, os, shutil
from datetime import datetime, date, time, timedelta
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Integer, Boolean, DateTime, Date, ForeignKey, Text, select, func, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / 'storage'
DATA.mkdir(exist_ok=True)
DB_PATH = DATA / 'habit_tracker.db'
engine = create_engine(f'sqlite:///{DB_PATH}', connect_args={'check_same_thread': False})
with engine.begin() as c:
    c.exec_driver_sql('PRAGMA journal_mode=WAL')
    c.exec_driver_sql('PRAGMA foreign_keys=ON')

class Base(DeclarativeBase): pass
class Habit(Base):
    __tablename__='habits'
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(120))
    category: Mapped[str]=mapped_column(String(40), default='Exercise')
    measurement_type: Mapped[str]=mapped_column(String(30), default='count')
    target_frequency: Mapped[int]=mapped_column(Integer, default=1)
    active: Mapped[bool]=mapped_column(Boolean, default=True)
    description: Mapped[str]=mapped_column(Text, default='')
    schedules: Mapped[list['Schedule']]=relationship(back_populates='habit', cascade='all, delete-orphan')
    sessions: Mapped[list['Session']]=relationship(back_populates='habit')
class Schedule(Base):
    __tablename__='habit_schedules'
    id: Mapped[int]=mapped_column(primary_key=True)
    habit_id: Mapped[int]=mapped_column(ForeignKey('habits.id', ondelete='CASCADE'))
    mode: Mapped[str]=mapped_column(String(20), default='flexible')
    slot_name: Mapped[str]=mapped_column(String(80), default='')
    preferred_time: Mapped[Optional[str]]=mapped_column(String(5), nullable=True)
    required: Mapped[bool]=mapped_column(Boolean, default=False)
    habit: Mapped[Habit]=relationship(back_populates='schedules')
class Session(Base):
    __tablename__='habit_sessions'
    id: Mapped[int]=mapped_column(primary_key=True)
    habit_id: Mapped[int]=mapped_column(ForeignKey('habits.id'))
    occurred_at: Mapped[datetime]=mapped_column(DateTime)
    duration_seconds: Mapped[Optional[int]]=mapped_column(Integer, nullable=True)
    repetitions: Mapped[Optional[int]]=mapped_column(Integer, nullable=True)
    reached_failure: Mapped[Optional[bool]]=mapped_column(Boolean, nullable=True)
    failure_type: Mapped[Optional[str]]=mapped_column(String(30), nullable=True)
    effort: Mapped[Optional[int]]=mapped_column(Integer, nullable=True)
    discomfort: Mapped[str]=mapped_column(String(80), default='')
    notes: Mapped[str]=mapped_column(Text, default='')
    habit: Mapped[Habit]=relationship(back_populates='sessions')
class Sleep(Base):
    __tablename__='sleep_sessions'
    id: Mapped[int]=mapped_column(primary_key=True)
    sleep_type: Mapped[str]=mapped_column(String(20))
    started_at: Mapped[datetime]=mapped_column(DateTime)
    ended_at: Mapped[datetime]=mapped_column(DateTime)
    quality: Mapped[Optional[int]]=mapped_column(Integer, nullable=True)
    notes: Mapped[str]=mapped_column(Text, default='')
class HabitRestDay(Base):
    __tablename__='habit_rest_days'
    __table_args__=(UniqueConstraint('habit_id','rest_date',name='uq_habit_rest_day'),)
    id: Mapped[int]=mapped_column(primary_key=True)
    habit_id: Mapped[int]=mapped_column(ForeignKey('habits.id',ondelete='CASCADE'),index=True)
    rest_date: Mapped[date]=mapped_column(Date,index=True)
    note: Mapped[str]=mapped_column(Text,default='')
class EyeCareEntry(Base):
    __tablename__='eye_care_entries'
    __table_args__=(UniqueConstraint('entry_date','exercise_key',name='uq_eye_care_date_exercise'),)
    id: Mapped[int]=mapped_column(primary_key=True)
    entry_date: Mapped[date]=mapped_column(Date, index=True)
    exercise_key: Mapped[str]=mapped_column(String(40))
    completed: Mapped[bool]=mapped_column(Boolean, default=False)
Base.metadata.create_all(engine)
SessionLocal=sessionmaker(engine, expire_on_commit=False)
app=FastAPI(title='Personal Habit Tracker', version='0.1.0')
app.add_middleware(CORSMiddleware, allow_origins=['http://localhost:5500','http://127.0.0.1:5500'], allow_methods=['*'], allow_headers=['*'])

class HabitIn(BaseModel):
    name:str; category:str='Exercise'; measurement_type:str='count'; target_frequency:int=Field(1, ge=1, le=30); description:str=''
    schedules:list[dict]=[]
class SessionIn(BaseModel):
    habit_id:int; occurred_at:datetime; duration_seconds:Optional[int]=None; repetitions:Optional[int]=None; reached_failure:Optional[bool]=None; failure_type:Optional[str]=None; effort:Optional[int]=Field(None, ge=1, le=10); discomfort:str=''; notes:str=''
class SleepIn(BaseModel):
    sleep_type:str; started_at:datetime; ended_at:datetime; quality:Optional[int]=Field(None, ge=1, le=5); notes:str=''
class EyeCareIn(BaseModel):
    entry_date:date
    exercise_key:str=Field(min_length=1,max_length=40)
    completed:bool

def habit_dict(h):
    return {'id':h.id,'name':h.name,'category':h.category,'measurement_type':h.measurement_type,'target_frequency':h.target_frequency,'active':h.active,'description':h.description,'schedules':[{'id':s.id,'mode':s.mode,'slot_name':s.slot_name,'preferred_time':s.preferred_time,'required':s.required} for s in h.schedules]}
def session_dict(s):
    return {'id':s.id,'habit_id':s.habit_id,'habit_name':s.habit.name,'occurred_at':s.occurred_at.isoformat(),'duration_seconds':s.duration_seconds,'repetitions':s.repetitions,'reached_failure':s.reached_failure,'failure_type':s.failure_type,'effort':s.effort,'discomfort':s.discomfort,'notes':s.notes}
def sleep_dict(s): return {'id':s.id,'sleep_type':s.sleep_type,'started_at':s.started_at.isoformat(),'ended_at':s.ended_at.isoformat(),'duration_minutes':int((s.ended_at-s.started_at).total_seconds()/60),'quality':s.quality,'notes':s.notes}

@app.get('/api/health')
def health(): return {'status':'ok','database':str(DB_PATH)}

@app.get('/api/eye-care')
def get_eye_care():
    with SessionLocal() as db:
        rows=db.scalars(select(EyeCareEntry).order_by(EyeCareEntry.entry_date.desc(),EyeCareEntry.id)).all()
        return [{'id':x.id,'entry_date':x.entry_date.isoformat(),'exercise_key':x.exercise_key,'completed':x.completed} for x in rows]

@app.put('/api/eye-care')
def save_eye_care(data:EyeCareIn):
    allowed={'up_down','side_to_side','clockwise','anticlockwise','figure_eight','near_far','blinking','palming'}
    if data.exercise_key not in allowed: raise HTTPException(400,'Unknown eye-care exercise')
    with SessionLocal() as db:
        row=db.scalar(select(EyeCareEntry).where(EyeCareEntry.entry_date==data.entry_date,EyeCareEntry.exercise_key==data.exercise_key))
        if row is None:
            row=EyeCareEntry(entry_date=data.entry_date,exercise_key=data.exercise_key,completed=data.completed);db.add(row)
        else: row.completed=data.completed
        db.commit();db.refresh(row)
        return {'id':row.id,'entry_date':row.entry_date.isoformat(),'exercise_key':row.exercise_key,'completed':row.completed}
@app.get('/api/rest-days')
def get_rest_days(start:Optional[date]=None,end:Optional[date]=None):
    with SessionLocal() as db:
        q=select(HabitRestDay).order_by(HabitRestDay.rest_date.desc())
        if start:q=q.where(HabitRestDay.rest_date>=start)
        if end:q=q.where(HabitRestDay.rest_date<=end)
        return [{'id':x.id,'habit_id':x.habit_id,'rest_date':x.rest_date.isoformat(),'note':x.note} for x in db.scalars(q).all()]
@app.put('/api/rest-days')
def set_rest_day(data:dict):
    try:
        hid=int(data.get('habit_id'))
        rest_date=date.fromisoformat(data.get('rest_date',''))
        note=str(data.get('note',''))
    except (TypeError,ValueError):
        raise HTTPException(400,'A valid habit_id and rest_date are required')
    with SessionLocal() as db:
        habit=db.get(Habit,hid)
        if not habit:raise HTTPException(404,'Habit not found')
        existing=db.scalar(select(HabitRestDay).where(HabitRestDay.habit_id==hid,HabitRestDay.rest_date==rest_date))
        if existing:
            db.delete(existing);db.commit()
            return {'resting':False,'habit_id':hid,'rest_date':rest_date.isoformat()}
        if db.scalar(select(func.count(Session.id)).where(Session.habit_id==hid,func.date(Session.occurred_at)==rest_date.isoformat())):
            raise HTTPException(409,'This habit already has a completed session on that date')
        row=HabitRestDay(habit_id=hid,rest_date=rest_date,note=note)
        db.add(row);db.commit();db.refresh(row)
        return {'id':row.id,'resting':True,'habit_id':hid,'rest_date':rest_date.isoformat(),'note':row.note}
@app.get('/api/habits')
def get_habits(active:bool=True):
    with SessionLocal() as db: return [habit_dict(h) for h in db.scalars(select(Habit).where(Habit.active==active).order_by(Habit.id)).all()]
@app.post('/api/habits')
def add_habit(data:HabitIn):
    with SessionLocal() as db:
        h=Habit(name=data.name,category=data.category,measurement_type=data.measurement_type,target_frequency=data.target_frequency,description=data.description)
        db.add(h); db.flush()
        for s in data.schedules: db.add(Schedule(habit_id=h.id,mode=s.get('mode','flexible'),slot_name=s.get('slot_name',''),preferred_time=s.get('preferred_time'),required=bool(s.get('required',False))))
        db.commit(); db.refresh(h); return habit_dict(h)
@app.patch('/api/habits/{hid}')
def update_habit(hid:int, data:dict):
    with SessionLocal() as db:
        h=db.get(Habit,hid)
        if not h: raise HTTPException(404,'Habit not found')
        for k in ['name','category','measurement_type','target_frequency','active','description']:
            if k in data: setattr(h,k,data[k])
        if 'schedules' in data:
            h.schedules.clear(); db.flush()
            for s in data['schedules']: h.schedules.append(Schedule(mode=s.get('mode','flexible'),slot_name=s.get('slot_name',''),preferred_time=s.get('preferred_time'),required=bool(s.get('required',False))))
        db.commit(); db.refresh(h); return habit_dict(h)
@app.post('/api/sessions')
def add_session(data:SessionIn):
    with SessionLocal() as db:
        if not db.get(Habit,data.habit_id): raise HTTPException(404,'Habit not found')
        s=Session(**data.model_dump()); db.add(s); db.commit(); db.refresh(s); return session_dict(s)
@app.get('/api/sessions')
def get_sessions(day:Optional[date]=None, limit:int=10000):
    with SessionLocal() as db:
        q=select(Session).order_by(Session.occurred_at.desc()).limit(limit)
        if day: q=select(Session).where(func.date(Session.occurred_at)==day.isoformat()).order_by(Session.occurred_at.desc())
        return [session_dict(s) for s in db.scalars(q).all()]
@app.delete('/api/sessions/{sid}')
def delete_session(sid:int):
    with SessionLocal() as db:
        s=db.get(Session,sid)
        if not s: raise HTTPException(404,'Session not found')
        db.delete(s); db.commit(); return {'deleted':sid}
def validate_sleep_interval(data:SleepIn):
    if data.ended_at <= data.started_at:
        raise HTTPException(400,'End time must be after start time')
    if (data.ended_at - data.started_at).total_seconds() > 24 * 60 * 60:
        raise HTTPException(400,'Sleep duration cannot exceed 24 hours. Check the start and end dates.')

@app.post('/api/sleep')
def add_sleep(data:SleepIn):
    validate_sleep_interval(data)
    with SessionLocal() as db:
        s=Sleep(**data.model_dump()); db.add(s); db.commit(); db.refresh(s); return sleep_dict(s)

@app.put('/api/sleep/{sid}')
def update_sleep(sid:int, data:SleepIn):
    validate_sleep_interval(data)
    with SessionLocal() as db:
        s=db.get(Sleep,sid)
        if not s: raise HTTPException(404,'Sleep record not found')
        for key,value in data.model_dump().items(): setattr(s,key,value)
        db.commit(); db.refresh(s); return sleep_dict(s)

@app.get('/api/sleep')
def get_sleep(limit:int=10000):
    with SessionLocal() as db: return [sleep_dict(s) for s in db.scalars(select(Sleep).order_by(Sleep.started_at.desc()).limit(limit)).all()]
@app.get('/api/dashboard')
def dashboard(day:date=date.today()):
    with SessionLocal() as db:
        habits=db.scalars(select(Habit).where(Habit.active==True)).all()
        sessions=db.scalars(select(Session).where(func.date(Session.occurred_at)==day.isoformat())).all()
        sleeps=db.scalars(select(Sleep).where(func.date(Sleep.ended_at)==day.isoformat()).order_by(Sleep.started_at.desc())).all()
        by={h.id:sum(1 for s in sessions if s.habit_id==h.id) for h in habits}
        return {'date':day.isoformat(),'habits':[{'id':h.id,'name':h.name,'target':h.target_frequency,'completed':by[h.id],'percent':min(100,round(by[h.id]/h.target_frequency*100))} for h in habits], 'sessions':[session_dict(s) for s in sessions], 'sleep':[sleep_dict(s) for s in sleeps], 'total_sleep_minutes':sum(x.duration_minutes for x in map(sleep_dict,sleeps))}
@app.get('/api/export/json')
def export_json():
    with SessionLocal() as db:
        data={'habits':[habit_dict(h) for h in db.scalars(select(Habit)).all()],'sessions':[session_dict(s) for s in db.scalars(select(Session)).all()],'sleep_sessions':[sleep_dict(s) for s in db.scalars(select(Sleep)).all()],'eye_care_entries':[{'id':x.id,'entry_date':x.entry_date.isoformat(),'exercise_key':x.exercise_key,'completed':x.completed} for x in db.scalars(select(EyeCareEntry)).all()],'habit_rest_days':[{'id':x.id,'habit_id':x.habit_id,'rest_date':x.rest_date.isoformat(),'note':x.note} for x in db.scalars(select(HabitRestDay)).all()]}
    return Response(json.dumps(data,indent=2),media_type='application/json',headers={'Content-Disposition':'attachment; filename=habit-tracker-export.json'})
@app.get('/api/export/sessions.csv')
def export_csv():
    with SessionLocal() as db: rows=[session_dict(s) for s in db.scalars(select(Session).order_by(Session.occurred_at)).all()]
    out=io.StringIO(); fields=list(rows[0].keys()) if rows else ['id','habit_id','habit_name','occurred_at','duration_seconds','repetitions','reached_failure','failure_type','effort','discomfort','notes']
    w=csv.DictWriter(out,fieldnames=fields); w.writeheader(); w.writerows(rows)
    return Response(out.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=habit-sessions.csv'})
@app.post('/api/backup')
def backup():
    target=DATA/'backups'; target.mkdir(exist_ok=True); name=f"habit-tracker-{datetime.now().strftime('%Y%m%d-%H%M%S')}.db"
    with engine.connect() as src:
        raw=src.connection.driver_connection
        dest=__import__('sqlite3').connect(target/name)
        raw.backup(dest); dest.close()
    return {'backup':name,'path':str(target/name)}

# Seed the first-use habits only when the database is empty.
with SessionLocal() as db:
    if db.scalar(select(func.count(Habit.id)))==0:
        wall=Habit(name='Wall Sit',category='Exercise',measurement_type='duration',target_frequency=3,description='Record hold duration in seconds.')
        push=Habit(name='Push-ups',category='Exercise',measurement_type='repetitions',target_frequency=3,description='Record repetitions and whether technical failure was reached.')
        db.add_all([wall,push]); db.commit()
