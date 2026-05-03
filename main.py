from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from database import SessionLocal, Member, Visit, Abonement
from database import SessionLocal, Member, Visit, Abonement, Admin
from datetime import datetime
import uvicorn

app = FastAPI()

@app.get("/", response_class=HTMLResponse)
async def index():
    with open("templates/index.html", encoding="utf-8") as f:
        html = f.read()
    return HTMLResponse(content=html)

@app.get("/login", response_class=HTMLResponse)
async def login_page():
    with open("templates/login.html", encoding="utf-8") as f:
        html = f.read()
    return HTMLResponse(content=html)

@app.post("/api/check-access")
async def check_access(code: str):
    db = SessionLocal()
    member = db.query(Member).filter(Member.access_code == code).first()
    
    if not member:
        db.close()
        raise HTTPException(status_code=404, detail="Код не найден")
    
    abonement = db.query(Abonement).filter(Abonement.member_id == member.id).first()
    
    if abonement.is_frozen:
        db.close()
        raise HTTPException(status_code=403, detail="Абонемент заморожен")
    
    if abonement.valid_until < datetime.now():
        db.close()
        raise HTTPException(status_code=403, detail="Срок абонемента истёк")
    
    if abonement.visits_left <= 0:
        db.close()
        raise HTTPException(status_code=403, detail="Закончились занятия")
    
    active_visit = db.query(Visit).filter(
        Visit.member_id == member.id,
        Visit.exit_time == None
    ).first()
    
    if active_visit:
        db.close()
        raise HTTPException(status_code=403, detail="Посетитель уже находится в клубе")
    
    abonement.visits_left -= 1
    new_visit = Visit(member_id=member.id, entry_time=datetime.now())
    db.add(new_visit)
    db.commit()
    db.refresh(new_visit)
    
    result = {
        "status": "Вход разрешён",
        "member_name": member.full_name,
        "visits_left": abonement.visits_left,
        "visit_id": new_visit.id
    }
    db.close()
    return result

@app.get("/api/status")
async def get_status():
    db = SessionLocal()
    active_visits = db.query(Visit).filter(Visit.exit_time == None).all()
    
    result = []
    for v in active_visits:
        member = db.query(Member).filter(Member.id == v.member_id).first()
        # Считаем, сколько минут прошло с входа
        now = datetime.now()
        delta = now - v.entry_time
        hours, remainder = divmod(int(delta.total_seconds()), 3600)
        minutes = remainder // 60
        if hours > 0:
            duration = f"{hours} ч {minutes} мин"
        else:
            duration = f"{minutes} мин"
        
        result.append({
            "visit_id": v.id,
            "name": member.full_name,
            "entry_time": v.entry_time.strftime("%H:%M"),
            "duration": duration
        })
    db.close()
    return result

@app.post("/api/exit/{visit_id}")
async def exit_member(visit_id: int):
    db = SessionLocal()
    visit = db.query(Visit).filter(Visit.id == visit_id).first()
    if visit:
        visit.exit_time = datetime.now()
        db.commit()
        db.close()
        return {"status": "Выход зафиксирован"}
    db.close()
    raise HTTPException(status_code=404, detail="Визит не найден")

# -------------------------------------------------------
# 5. API: Получить полную информацию о клиенте
# -------------------------------------------------------
@app.get("/api/member/{code}")
async def get_member(code: str):
    db = SessionLocal()
    member = db.query(Member).filter(Member.access_code == code).first()
    if not member:
        db.close()
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    abonement = db.query(Abonement).filter(Abonement.member_id == member.id).first()
    total_visits = db.query(Visit).filter(Visit.member_id == member.id).count()
    
    # Сохраняем данные ДО закрытия базы
    photo = member.photo or ""
    
    db.close()
    return {
        "full_name": member.full_name,
        "phone": member.phone,
        "access_code": member.access_code,
        "photo": photo,
        "abonement_type": abonement.type_name,
        "visits_total": abonement.visits_total,
        "visits_left": abonement.visits_left,
        "is_frozen": abonement.is_frozen,
        "valid_until": abonement.valid_until.strftime("%d.%m.%Y"),
        "total_visits_all_time": total_visits
    }

# -------------------------------------------------------
# 6. API: Продлить абонемент
# -------------------------------------------------------
@app.post("/api/renew")
async def renew_abonement(code: str, days: int = 30, visits: int = 0):
    db = SessionLocal()
    member = db.query(Member).filter(Member.access_code == code).first()
    if not member:
        db.close()
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    abonement = db.query(Abonement).filter(Abonement.member_id == member.id).first()
    
    from datetime import timedelta
    if abonement.valid_until < datetime.now():
        abonement.valid_until = datetime.now() + timedelta(days=days)
    else:
        abonement.valid_until = abonement.valid_until + timedelta(days=days)
    
    abonement.visits_total += visits
    abonement.visits_left += visits
    abonement.is_frozen = False
    
    db.commit()
    
    # Сохраняем данные ДО закрытия сессии
    new_valid_until = abonement.valid_until.strftime("%d.%m.%Y")
    new_visits_total = abonement.visits_total
    new_visits_left = abonement.visits_left
    
    db.close()
    
    return {
        "status": "Абонемент продлён",
        "valid_until": new_valid_until,
        "visits_total": new_visits_total,
        "visits_left": new_visits_left
    }

# -------------------------------------------------------
# 7. API: Обнулить абонемент
# -------------------------------------------------------
@app.post("/api/reset")
async def reset_abonement(code: str):
    db = SessionLocal()
    member = db.query(Member).filter(Member.access_code == code).first()
    if not member:
        db.close()
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    abonement = db.query(Abonement).filter(Abonement.member_id == member.id).first()
    abonement.visits_left = 0
    abonement.is_frozen = True
    
    db.commit()
    db.close()
    return {"status": "Абонемент обнулён и заморожен", "visits_left": 0}

# -------------------------------------------------------
# 8. API: Заморозить/разморозить
# -------------------------------------------------------
@app.post("/api/toggle-freeze")
async def toggle_freeze(code: str):
    db = SessionLocal()
    member = db.query(Member).filter(Member.access_code == code).first()
    if not member:
        db.close()
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    abonement = db.query(Abonement).filter(Abonement.member_id == member.id).first()
    abonement.is_frozen = not abonement.is_frozen
    
    db.commit()
    status_text = "заморожен" if abonement.is_frozen else "разморожен"
    is_frozen = abonement.is_frozen
    db.close()
    return {"status": f"Абонемент {status_text}", "is_frozen": is_frozen}

# -------------------------------------------------------
# 9. API: Удалить клиента
# -------------------------------------------------------
@app.delete("/api/member/{code}")
async def delete_member(code: str):
    db = SessionLocal()
    member = db.query(Member).filter(Member.access_code == code).first()
    if not member:
        db.close()
        raise HTTPException(status_code=404, detail="Клиент не найден")
    
    # Удаляем визиты
    db.query(Visit).filter(Visit.member_id == member.id).delete()
    # Удаляем абонемент
    db.query(Abonement).filter(Abonement.member_id == member.id).delete()
    # Удаляем клиента
    db.delete(member)
    db.commit()
    db.close()
    return {"status": f"Клиент {code} удалён"}

# -------------------------------------------------------
# 10. API: Добавить клиента
# -------------------------------------------------------
@app.post("/api/member")
async def add_member(full_name: str, phone: str, access_code: str, type_name: str = "Безлимит", visits: int = 10, photo: str = ""):
    db = SessionLocal()
    
    # Проверяем, нет ли уже такого кода
    existing = db.query(Member).filter(Member.access_code == access_code).first()
    if existing:
        db.close()
        raise HTTPException(status_code=400, detail="Клиент с таким кодом уже существует")
    
    member = Member(full_name=full_name, phone=phone, access_code=access_code, photo=photo)
    db.add(member)
    db.flush()
    
    abon = Abonement(member_id=member.id, type_name=type_name, visits_total=visits, visits_left=visits)
    db.add(abon)
    db.commit()
    db.close()
    return {"status": f"Клиент {full_name} добавлен", "code": access_code}

@app.get("/api/all-members")
async def get_all_members():
    db = SessionLocal()
    members = db.query(Member).all()
    result = []
    for m in members:
        ab = db.query(Abonement).filter(Abonement.member_id == m.id).first()
        result.append({
            "full_name": m.full_name,
            "phone": m.phone,
            "access_code": m.access_code,
            "photo": m.photo or "",
            "type_name": ab.type_name if ab else "—",
            "visits_left": ab.visits_left if ab else 0,
            "is_frozen": ab.is_frozen if ab else False
        })
    db.close()
    return result

# -------------------------------------------------------
# 12. API: Авторизация админа
# -------------------------------------------------------
@app.post("/api/login")
async def login(username: str, password: str):
    db = SessionLocal()
    admin = db.query(Admin).filter(Admin.username == username, Admin.password == password).first()
    db.close()
    if admin:
        return {"status": "ok", "token": "admin_token_123"}
    raise HTTPException(status_code=401, detail="Неверный логин или пароль")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000)