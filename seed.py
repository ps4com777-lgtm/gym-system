from database import SessionLocal, Member, Abonement

db = SessionLocal()

# Список клиентов 
clients = [
    {"name": "Михаил Литвин Литенерджев", "phone": "89991234567", "code": "1337", "type": "Безлимит", "visits": 1000, "photo": "https://i.pinimg.com/736x/51/40/df/5140df1bfd520a160fb773e35e118e63.jpg"},
    {"name": "Хуторной Маским Станиславович", "phone": "89997654321", "code": "5678", "type": "Безлимит", "visits": 11, "photo": "https://metropolis-online.ru/upload/iblock/38b/c3z9hbvvt2u9nxxocpiyb5oc6rynvjap.jpg" },
    {"name": "Петров Иван Васильевич", "phone": "89991234567", "code": "1234", "type": "Безлимит", "visits": 10, "photo": "https://img.freepik.com/premium-photo/portrait-young-man-standing-against-city_1048944-16255569.jpg?semt=ais_hybrid&w=740&q=80"},
    {"name": "Ладейщиков Роман Артемович", "phone": "89993334455", "code": "0909", "type": "Безлимит", "visits": 120, "photo": "https://sun9-76.userapi.com/s/v1/ig1/Ppr82um5e2V11AF8B7oQrWmSkHdOwvvQPHswfFl7kfgipeMhv355Ffft-IZ5dct6tymhkCX_.jpg?quality=96&as=32x43,48x64,72x96,108x144,160x213,240x320,360x480,480x640,540x720,640x853,720x960,1080x1440,1280x1707,1440x1920,1620x2160&from=bu&cs=1620x0" },
    {"name": "Лионелев Петр Афанененков", "phone": "89991112233", "code": "7890", "type": "Вечерний", "visits": 4, "photo": "https://i.pinimg.com/736x/49/5f/f4/495ff4e981ef87871329838447570c16.jpg"},
]

for c in clients:
    member = Member(
        full_name=c["name"],
        phone=c["phone"],
        access_code=c["code"],
        photo=c.get("photo", "")
    )
    db.add(member)
    db.flush()
    
    abon = Abonement(
        member_id=member.id,
        type_name=c["type"],
        visits_total=c["visits"],
        visits_left=c["visits"]
    )
    db.add(abon)
    print(f"✅ Добавлен: {c['name']} (код: {c['code']}, фото: {c.get('photo', 'нет')})")

    from database import Admin
admin = Admin(username="sunpex", password="12345")
db.add(admin)
print("✅ Админ добавлен")

db.commit()
db.close() 