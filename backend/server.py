from fastapi import FastAPI, APIRouter, HTTPException, Depends, status, UploadFile, File, Form
from fastapi.responses import FileResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
import jwt
import aiofiles
import shutil
from collections import defaultdict
import random
import resend

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Settings
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# Resend Email Configuration
resend.api_key = os.environ.get('RESEND_API_KEY')
EMAIL_FROM = os.environ.get('EMAIL_FROM', 'onboarding@resend.dev')

# Create uploads directory
UPLOADS_DIR = ROOT_DIR / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)

# Create the main app
app = FastAPI()

# IMPORTANT: Mount static files FIRST, before any routers
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# Create API router
api_router = APIRouter(prefix="/api")

# ============= MODELS =============

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class VerifyCodeRequest(BaseModel):
    email: EmailStr
    code: str

class ResetPasswordRequest(BaseModel):
    email: EmailStr
    code: str
    new_password: str

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    username: str
    email: str
    is_admin: bool = False
    created_at: str
    favorites: List[str] = []

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: User

class PostStats(BaseModel):
    views: int = 0
    downloads: int = 0
    favorites: int = 0
    comments: int = 0

class PostFile(BaseModel):
    filename: str
    filepath: str
    file_type: str
    size: int

class Post(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    title: str
    description: str
    tags: List[str] = []
    categories: List[str] = []
    cover_image: Optional[str] = None
    files: List[PostFile] = []
    youtube_url: Optional[str] = None
    created_at: str
    updated_at: str
    author_id: str
    author_username: str
    stats: PostStats

class PostCreate(BaseModel):
    title: str
    description: str
    tags: List[str] = []
    categories: List[str] = []
    youtube_url: Optional[str] = None

class Comment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    post_id: str
    user_id: str
    username: str
    content: str
    parent_comment_id: Optional[str] = None
    created_at: str
    replies: List['Comment'] = []

class CommentCreate(BaseModel):
    content: str
    parent_comment_id: Optional[str] = None

# ============= AUTH HELPERS =============

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        
        user_doc = await db.users.find_one({"id": user_id}, {"_id": 0})
        if not user_doc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        
        return User(**user_doc)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

async def get_admin_user(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return current_user

# ============= AUTH ROUTES =============

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"$or": [{"email": user_data.email}, {"username": user_data.username}]}, {"_id": 0})
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    user = User(
        id=str(uuid.uuid4()),
        username=user_data.username,
        email=user_data.email,
        is_admin=False,
        created_at=datetime.now(timezone.utc).isoformat(),
        favorites=[]
    )
    
    user_doc = user.model_dump()
    user_doc["password_hash"] = hash_password(user_data.password)
    
    await db.users.insert_one(user_doc)
    
    token = create_access_token({"sub": user.id})
    return TokenResponse(access_token=token, user=user)

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    user_doc = await db.users.find_one({"username": credentials.username}, {"_id": 0})
    if not user_doc or not verify_password(credentials.password, user_doc["password_hash"]):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    
    # Check for hardcoded admin
    if credentials.username == "matheus1414131" and credentials.password == "1234Masatata*":
        user_doc["is_admin"] = True
        await db.users.update_one({"username": credentials.username}, {"$set": {"is_admin": True}})
    
    user = User(**user_doc)
    token = create_access_token({"sub": user.id})
    return TokenResponse(access_token=token, user=user)

@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@api_router.post("/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    """Send verification code via email using Resend"""
    user = await db.users.find_one({"email": request.email}, {"_id": 0})
    if not user:
        # Don't reveal if email exists for security
        return {"message": "Se o email existir, você receberá um código de verificação"}
    
    # Generate 6-digit verification code
    verification_code = str(random.randint(100000, 999999))
    
    # Store code in database with expiration (10 minutes)
    expiration = datetime.now(timezone.utc) + timedelta(minutes=10)
    
    await db.verification_codes.update_one(
        {"email": request.email},
        {
            "$set": {
                "code": verification_code,
                "expires_at": expiration.isoformat(),
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        },
        upsert=True
    )
    
    # Send email via Resend
    try:
        params = {
            "from": EMAIL_FROM,
            "to": [request.email],
            "subject": "Código de Verificação - Recuperação de Senha",
            "html": f"""
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <h2 style="color: #6366f1;">Recuperação de Senha</h2>
                    <p>Você solicitou a recuperação de senha.</p>
                    <p>Use o código abaixo para redefinir sua senha:</p>
                    <div style="background-color: #f3f4f6; padding: 20px; border-radius: 8px; text-align: center; margin: 20px 0;">
                        <h1 style="color: #6366f1; font-size: 36px; margin: 0; letter-spacing: 8px;">{verification_code}</h1>
                    </div>
                    <p style="color: #666;">Este código expira em 10 minutos.</p>
                    <p style="color: #666; font-size: 12px;">Se você não solicitou esta recuperação, ignore este email.</p>
                </div>
            """
        }
        
        email_response = resend.Emails.send(params)
        logger.info(f"Verification code sent to {request.email}. Code: {verification_code}")
        
        return {"message": "Código de verificação enviado para seu email"}
    
    except Exception as e:
        logger.error(f"Failed to send email: {str(e)}")
        raise HTTPException(status_code=500, detail="Erro ao enviar email")

@api_router.post("/auth/verify-code")
async def verify_code(request: VerifyCodeRequest):
    """Verify the code sent to email"""
    code_doc = await db.verification_codes.find_one({"email": request.email}, {"_id": 0})
    
    if not code_doc:
        raise HTTPException(status_code=400, detail="Código não encontrado")
    
    # Check if code expired
    expires_at = datetime.fromisoformat(code_doc["expires_at"])
    if datetime.now(timezone.utc) > expires_at:
        await db.verification_codes.delete_one({"email": request.email})
        raise HTTPException(status_code=400, detail="Código expirado. Solicite um novo código")
    
    # Verify code
    if code_doc["code"] != request.code:
        raise HTTPException(status_code=400, detail="Código inválido")
    
    return {"message": "Código verificado com sucesso"}

@api_router.post("/auth/reset-password")
async def reset_password(request: ResetPasswordRequest):
    """Reset password after code verification"""
    # Verify code one more time
    code_doc = await db.verification_codes.find_one({"email": request.email}, {"_id": 0})
    
    if not code_doc:
        raise HTTPException(status_code=400, detail="Código não encontrado")
    
    # Check if code expired
    expires_at = datetime.fromisoformat(code_doc["expires_at"])
    if datetime.now(timezone.utc) > expires_at:
        await db.verification_codes.delete_one({"email": request.email})
        raise HTTPException(status_code=400, detail="Código expirado")
    
    # Verify code
    if code_doc["code"] != request.code:
        raise HTTPException(status_code=400, detail="Código inválido")
    
    # Check if user exists
    user = await db.users.find_one({"email": request.email}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")
    
    # Hash new password
    new_hash = hash_password(request.new_password)
    
    # Update password
    await db.users.update_one(
        {"email": request.email},
        {"$set": {"password_hash": new_hash}}
    )
    
    # Delete used verification code
    await db.verification_codes.delete_one({"email": request.email})
    
    logger.info(f"Password reset successful for email: {request.email}")
    
    return {"message": "Senha redefinida com sucesso!"}

# ============= POST ROUTES =============

@api_router.get("/posts")
async def get_posts(
    search: Optional[str] = None,
    category: Optional[str] = None,
    sort_by: str = "recent",  # recent, downloads, favorites, comments
    limit: int = 50
):
    query = {}
    
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$regex": search, "$options": "i"}}
        ]
    
    if category:
        query["categories"] = category
    
    # Sorting
    sort_field = "created_at"
    sort_order = -1
    
    if sort_by == "downloads":
        sort_field = "stats.downloads"
    elif sort_by == "favorites":
        sort_field = "stats.favorites"
    elif sort_by == "comments":
        sort_field = "stats.comments"
    
    posts = await db.posts.find(query, {"_id": 0}).sort(sort_field, sort_order).limit(limit).to_list(limit)
    return posts

@api_router.get("/posts/{post_id}")
async def get_post(post_id: str):
    post = await db.posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post

@api_router.post("/posts", response_model=Post)
async def create_post(
    title: str = Form(...),
    description: str = Form(...),
    tags: str = Form(default=""),
    categories: str = Form(default=""),
    youtube_url: Optional[str] = Form(default=None),
    cover_image: Optional[UploadFile] = File(default=None),
    files: List[UploadFile] = File(default=[]),
    current_user: User = Depends(get_admin_user)
):
    post_id = str(uuid.uuid4())
    
    # Handle cover image
    cover_image_path = None
    if cover_image:
        ext = Path(cover_image.filename).suffix
        cover_filename = f"cover_{post_id}{ext}"
        cover_path = UPLOADS_DIR / cover_filename
        async with aiofiles.open(cover_path, 'wb') as f:
            content = await cover_image.read()
            await f.write(content)
        cover_image_path = f"/uploads/{cover_filename}"
    
    # Handle files
    post_files = []
    for file in files:
        ext = Path(file.filename).suffix
        unique_filename = f"{post_id}_{uuid.uuid4().hex[:8]}{ext}"
        file_path = UPLOADS_DIR / unique_filename
        
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        file_type = "video" if ext.lower() in [".mp4", ".webm", ".mov", ".avi"] else "document"
        
        post_files.append(PostFile(
            filename=file.filename,
            filepath=f"/uploads/{unique_filename}",
            file_type=file_type,
            size=len(content)
        ).model_dump())
    
    tags_list = [t.strip() for t in tags.split(",") if t.strip()]
    categories_list = [c.strip() for c in categories.split(",") if c.strip()]
    
    post = Post(
        id=post_id,
        title=title,
        description=description,
        tags=tags_list,
        categories=categories_list,
        cover_image=cover_image_path,
        files=post_files,
        youtube_url=youtube_url,
        created_at=datetime.now(timezone.utc).isoformat(),
        updated_at=datetime.now(timezone.utc).isoformat(),
        author_id=current_user.id,
        author_username=current_user.username,
        stats=PostStats()
    )
    
    await db.posts.insert_one(post.model_dump())
    return post

@api_router.put("/posts/{post_id}", response_model=Post)
async def update_post(
    post_id: str,
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    categories: Optional[str] = Form(None),
    youtube_url: Optional[str] = Form(None),
    cover_image: Optional[UploadFile] = File(default=None),
    current_user: User = Depends(get_admin_user)
):
    post = await db.posts.find_one({"id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    update_data = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    if title:
        update_data["title"] = title
    if description:
        update_data["description"] = description
    if tags is not None:
        update_data["tags"] = [t.strip() for t in tags.split(",") if t.strip()]
    if categories is not None:
        update_data["categories"] = [c.strip() for c in categories.split(",") if c.strip()]
    if youtube_url is not None:
        update_data["youtube_url"] = youtube_url
    
    if cover_image:
        ext = Path(cover_image.filename).suffix
        cover_filename = f"cover_{post_id}{ext}"
        cover_path = UPLOADS_DIR / cover_filename
        async with aiofiles.open(cover_path, 'wb') as f:
            content = await cover_image.read()
            await f.write(content)
        update_data["cover_image"] = f"/uploads/{cover_filename}"
    
    await db.posts.update_one({"id": post_id}, {"$set": update_data})
    
    updated_post = await db.posts.find_one({"id": post_id}, {"_id": 0})
    return Post(**updated_post)

@api_router.delete("/posts/{post_id}")
async def delete_post(post_id: str, current_user: User = Depends(get_admin_user)):
    result = await db.posts.delete_one({"id": post_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Post not found")
    
    # Delete comments
    await db.comments.delete_many({"post_id": post_id})
    
    return {"message": "Post deleted successfully"}

@api_router.post("/posts/{post_id}/view")
async def increment_view(post_id: str):
    await db.posts.update_one({"id": post_id}, {"$inc": {"stats.views": 1}})
    return {"message": "View counted"}

@api_router.post("/posts/{post_id}/download")
async def increment_download(post_id: str):
    await db.posts.update_one({"id": post_id}, {"$inc": {"stats.downloads": 1}})
    return {"message": "Download counted"}

@api_router.get("/download/{filename}")
async def download_file(filename: str):
    from fastapi.responses import FileResponse
    file_path = UPLOADS_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    # Force download instead of opening in browser
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='application/octet-stream',
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )

@api_router.get("/file/{filename}")
async def serve_file(filename: str):
    """Serve files (images, videos) for display"""
    file_path = UPLOADS_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    # Determine media type based on extension
    ext = filename.lower().split('.')[-1]
    media_type_map = {
        'png': 'image/png',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'gif': 'image/gif',
        'webp': 'image/webp',
        'svg': 'image/svg+xml',
        'ico': 'image/x-icon',
        'mp4': 'video/mp4',
        'webm': 'video/webm',
        'mov': 'video/quicktime',
    }
    
    media_type = media_type_map.get(ext, 'application/octet-stream')
    
    return FileResponse(
        path=file_path,
        media_type=media_type
    )

# ============= FAVORITES =============

@api_router.post("/posts/{post_id}/favorite")
async def toggle_favorite(post_id: str, current_user: User = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user.id}, {"_id": 0})
    favorites = user.get("favorites", [])
    
    if post_id in favorites:
        # Remove favorite
        await db.users.update_one({"id": current_user.id}, {"$pull": {"favorites": post_id}})
        await db.posts.update_one({"id": post_id}, {"$inc": {"stats.favorites": -1}})
        return {"favorited": False}
    else:
        # Add favorite
        await db.users.update_one({"id": current_user.id}, {"$addToSet": {"favorites": post_id}})
        await db.posts.update_one({"id": post_id}, {"$inc": {"stats.favorites": 1}})
        return {"favorited": True}

@api_router.get("/users/me/favorites")
async def get_favorites(current_user: User = Depends(get_current_user)):
    user = await db.users.find_one({"id": current_user.id}, {"_id": 0})
    favorite_ids = user.get("favorites", [])
    
    if not favorite_ids:
        return []
    
    posts = await db.posts.find({"id": {"$in": favorite_ids}}, {"_id": 0}).to_list(100)
    return posts

# ============= COMMENTS =============

@api_router.get("/posts/{post_id}/comments")
async def get_comments(post_id: str):
    comments = await db.comments.find({"post_id": post_id, "parent_comment_id": None}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    
    # Get replies for each comment
    for comment in comments:
        replies = await db.comments.find({"parent_comment_id": comment["id"]}, {"_id": 0}).sort("created_at", 1).to_list(1000)
        comment["replies"] = replies
    
    return comments

@api_router.post("/posts/{post_id}/comments", response_model=Comment)
async def create_comment(
    post_id: str,
    comment_data: CommentCreate,
    current_user: User = Depends(get_current_user)
):
    comment = Comment(
        id=str(uuid.uuid4()),
        post_id=post_id,
        user_id=current_user.id,
        username=current_user.username,
        content=comment_data.content,
        parent_comment_id=comment_data.parent_comment_id,
        created_at=datetime.now(timezone.utc).isoformat(),
        replies=[]
    )
    
    await db.comments.insert_one(comment.model_dump())
    
    # Increment comment count
    await db.posts.update_one({"id": post_id}, {"$inc": {"stats.comments": 1}})
    
    return comment

# ============= CATEGORIES =============

@api_router.get("/categories")
async def get_categories():
    # Get all unique categories
    posts = await db.posts.find({}, {"_id": 0, "categories": 1}).to_list(10000)
    categories = set()
    for post in posts:
        categories.update(post.get("categories", []))
    return list(categories)

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    # Create admin user if doesn't exist
    admin = await db.users.find_one({"username": "matheus1414131"}, {"_id": 0})
    if not admin:
        admin_user = User(
            id=str(uuid.uuid4()),
            username="matheus1414131",
            email="estophechaves@gmail.com",
            is_admin=True,
            created_at=datetime.now(timezone.utc).isoformat(),
            favorites=[]
        )
        admin_doc = admin_user.model_dump()
        admin_doc["password_hash"] = hash_password("1234Masatata*")
        await db.users.insert_one(admin_doc)
        logger.info("Admin user created")
    else:
        # Update email if needed
        if admin.get("email") != "estophechaves@gmail.com":
            await db.users.update_one(
                {"username": "matheus1414131"}, 
                {"$set": {"email": "estophechaves@gmail.com"}}
            )
            logger.info("Admin email updated")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()