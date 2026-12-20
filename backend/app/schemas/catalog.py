from pydantic import BaseModel, Field

class BusinessIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    type: str = "ecommerce"
    description: str = ""
    email: str = ""
    phone: str = ""
    address: str = ""
    logo: str = ""

class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    description: str = ""
    category: str = "General"
    price: float = Field(ge=0)
    stock: int = Field(ge=0)
    status: str = "active"
    featured: bool = False
    image: str = ""
