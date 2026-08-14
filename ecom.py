from fastapi import FastAPI, HTTPException, Depends
from sqlmodel import SQLModel, create_engine, Session, Field, select
from pydantic import EmailStr
from typing import Optional
from contextlib import asynccontextmanager

#Ecommerce inventory & Order service

class Productcreate(SQLModel):
  name: str
  price: float
  stock_quantity: int

class Product(Productcreate, table=True):
  id: Optional[int] = Field(default=None, primary_key=True)

class Ordercreate(SQLModel):
  customer_name: str
  product_name: str
  quantity: int

class Order(Ordercreate, table=True):
  id: Optional[int] = Field(default=None, primary_key=True)
  total_price: float = Field(default=0.0)

sqlite_filename = "Ecommerce.db"
sqlite_url = f"sqlite:///{sqlite_filename}"
engine = create_engine(sqlite_url, echo=True)

def create_db_and_table():
  SQLModel.metadata.create_all(engine)

def get_session():
  with Session(engine) as session:
    yield session

@asynccontextmanager
async def lifespan(app: FastAPI):
  create_db_and_table()
  yield

app = FastAPI(lifespan=lifespan)

@app.get("/")
def Api():
  return "Api is Live"

@app.post("/product")
def create_product(product:Productcreate, session: Session=Depends(get_session)):
  db_product = Product.model_validate(product)
  session.add(db_product)
  session.commit()
  session.refresh(db_product)
  return db_product

@app.get("/product")
def read_product(session:Session=Depends(get_session)):
  statement = select(Product)
  product = session.exec(statement).all()
  return product

@app.get("/product/name")
def read_product_name(name: str, session:Session=Depends(get_session)):
  statement = select(Product).where(Product.name == name.capitalize())
  name = session.exec(statement).all()

  if name:
    return name
  else:
    return "Product not Found"

@app.post("/order")
def create_order(order: Ordercreate, session:Session=Depends(get_session)):
  db_order = Order.model_validate(order)
  statement = select(Product).where(db_order.product_name.capitalize() == Product.name)
  db_product = session.exec(statement).first()

  if not db_product:
    return "Product Not Available"
  elif db_product.stock_quantity < db_order.quantity:
    return "Insufficient Stocks"
  else:
    db_order.total_price = db_order.quantity * db_product.price

    db_product.stock_quantity -= db_order.quantity

    session.add(db_product)
    session.add(db_order)
    session.commit()
    session.refresh(db_order)
    return db_order

@app.get("/order")
def read_order(session: Session=Depends(get_session)):
  statement = select(Order)
  db_order = session.exec(statement).all()
  return db_order

@app.get("/order/name")
def read_order_name(name: str, session:Session=Depends(get_session)):
  statement = select(Order).where(Order.product_name == name)
  db_name = session.exec(statement).first()

  if db_name:
   return db_name
  else:
    return f"No Recent order for {name}"

@app.put("/product/new_stock")
def update_product(product_name: str, new_stock: int, session: Session=Depends(get_session)):
  statement = select(Product).where(Product.name == product_name)
  db_product_name = session.exec(statement).first()
 
  if not db_product_name:
    return "Product Not Available"
  else: 
    db_product_name.stock_quantity += new_stock

  session.add(db_product_name)
  session.commit()
  session.refresh(db_product_name)
  return db_product_name

