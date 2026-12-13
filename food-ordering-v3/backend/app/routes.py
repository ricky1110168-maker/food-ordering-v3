import os
from datetime import datetime, date, time, timedelta
from functools import wraps
from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash
from .db import db
from .models import MenuItem, Order, OrderItem

api = Blueprint("api", __name__, url_prefix="/api")

def fail(message, code=400):
    return jsonify(success=False, message=message), code

def admin_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            return fail("請先登入管理員帳號。", 401)
        return fn(*args, **kwargs)
    return wrapped

def item_json(x):
    return {"id":x.id,"name":x.name,"price":x.price,"category":x.category,"emoji":x.emoji,"active":x.active}

def order_json(o):
    return {"id":o.id,"customer":o.customer,"total":o.total,"status":o.status,
            "created_at":o.created_at.strftime("%Y-%m-%d %H:%M"),
            "items":[{"name":i.item_name,"price":i.price,"quantity":i.quantity} for i in o.items]}

@api.post("/admin/login")
def admin_login():
    data = request.get_json(silent=True) or {}
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not password:
        return fail("尚未設定 ADMIN_PASSWORD，請在主機環境變數設定管理員密碼。", 503)
    if data.get("username") != username or not check_password_hash(password, str(data.get("password",""))):
        return fail("帳號或密碼錯誤。", 401)
    session.clear()
    session["is_admin"] = True
    return jsonify(success=True, message="登入成功")

@api.get("/admin/me")
def admin_me():
    return jsonify(success=True, data={"logged_in":bool(session.get("is_admin"))})

@api.post("/admin/logout")
def admin_logout():
    session.clear()
    return jsonify(success=True)

@api.get("/menu")
def get_menu():
    rows = MenuItem.query.filter_by(active=True).order_by(MenuItem.id).all()
    return jsonify(success=True, data=[item_json(x) for x in rows])

@api.get("/admin/menu")
@admin_required
def admin_menu():
    rows = MenuItem.query.order_by(MenuItem.id).all()
    return jsonify(success=True, data=[item_json(x) for x in rows])

@api.post("/admin/menu")
@admin_required
def add_menu():
    d = request.get_json(silent=True) or {}
    name = str(d.get("name","")).strip()
    category = str(d.get("category","")).strip()
    emoji = str(d.get("emoji","🍽️")).strip()[:12]
    try: price = int(d.get("price"))
    except (ValueError, TypeError): return fail("價格必須是整數。")
    if not name or not category or price < 0 or price > 100000:
        return fail("請輸入正確的餐點名稱、分類及價格。")
    x = MenuItem(name=name[:80], price=price, category=category[:30], emoji=emoji or "🍽️")
    db.session.add(x); db.session.commit()
    return jsonify(success=True, data=item_json(x)), 201

@api.put("/admin/menu/<int:item_id>")
@admin_required
def edit_menu(item_id):
    x = db.session.get(MenuItem, item_id)
    if not x: return fail("找不到餐點。",404)
    d = request.get_json(silent=True) or {}
    name = str(d.get("name",x.name)).strip()
    category = str(d.get("category",x.category)).strip()
    try: price = int(d.get("price",x.price))
    except (ValueError, TypeError): return fail("價格必須是整數。")
    if not name or not category or price < 0: return fail("餐點資料不正確。")
    x.name=name[:80]; x.category=category[:30]; x.price=price
    x.emoji=str(d.get("emoji",x.emoji)).strip()[:12] or "🍽️"
    x.active=bool(d.get("active",x.active))
    db.session.commit()
    return jsonify(success=True,data=item_json(x))

@api.delete("/admin/menu/<int:item_id>")
@admin_required
def delete_menu(item_id):
    x=db.session.get(MenuItem,item_id)
    if not x: return fail("找不到餐點。",404)
    x.active=False
    db.session.commit()
    return jsonify(success=True,message="餐點已下架。")

@api.post("/orders")
def create_order():
    d=request.get_json(silent=True) or {}
    customer=str(d.get("customer","")).strip()
    items=d.get("items",[])
    if not customer or len(customer)>50: return fail("請填寫正確的顧客姓名。")
    if not isinstance(items,list) or not items: return fail("購物車是空的。")
    quantities={}
    try:
        for item in items:
            iid=int(item["id"]); q=int(item["quantity"])
            if q<1 or q>99: return fail("每項餐點數量需介於 1 到 99。")
            quantities[iid]=quantities.get(iid,0)+q
    except (KeyError,ValueError,TypeError): return fail("訂單資料格式錯誤。")
    menu={x.id:x for x in MenuItem.query.filter(MenuItem.id.in_(list(quantities))).filter_by(active=True).all()}
    if len(menu)!=len(quantities): return fail("部分餐點已停售。")
    total=sum(menu[i].price*q for i,q in quantities.items())
    order=Order(customer=customer,total=total,status="新訂單")
    db.session.add(order); db.session.flush()
    for iid,q in quantities.items():
        x=menu[iid]
        db.session.add(OrderItem(order_id=order.id,menu_id=iid,item_name=x.name,price=x.price,quantity=q))
    db.session.commit()
    return jsonify(success=True,data={"order_id":order.id,"total":total}),201

@api.get("/admin/orders")
@admin_required
def admin_orders():
    rows=Order.query.order_by(Order.created_at.desc()).limit(200).all()
    return jsonify(success=True,data=[order_json(x) for x in rows])

@api.patch("/admin/orders/<int:order_id>")
@admin_required
def update_order(order_id):
    o=db.session.get(Order,order_id)
    if not o: return fail("找不到訂單。",404)
    status=(request.get_json(silent=True) or {}).get("status")
    if status not in ["新訂單","製作中","已完成","已取消"]: return fail("不支援的訂單狀態。")
    o.status=status; db.session.commit()
    return jsonify(success=True,data=order_json(o))

@api.delete("/admin/orders/<int:order_id>")
@admin_required
def cancel_order(order_id):
    o=db.session.get(Order,order_id)
    if not o: return fail("找不到訂單。",404)
    o.status="已取消"; db.session.commit()
    return jsonify(success=True,message="訂單已取消。")

@api.get("/admin/dashboard")
@admin_required
def admin_dashboard():
    today=date.today()
    start=datetime.combine(today,time.min)
    end=start+timedelta(days=1)
    orders=Order.query.filter(Order.created_at>=start,Order.created_at<end,Order.status!="已取消").all()
    total_orders=Order.query.filter(Order.status!="已取消").count()
    total_revenue=db.session.query(db.func.coalesce(db.func.sum(Order.total),0)).filter(Order.status!="已取消").scalar()
    return jsonify(success=True,data={
        "today_orders":len(orders),
        "today_revenue":sum(x.total for x in orders),
        "total_orders":total_orders,
        "total_revenue":int(total_revenue or 0),
        "menu_count":MenuItem.query.filter_by(active=True).count()
    })
