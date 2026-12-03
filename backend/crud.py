import os
from contextlib import asynccontextmanager
import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, HTTPException,status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
import bcrypt
from typing import Optional

#database configuration
def connect_DB():
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        if database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)
        return psycopg2.connect(database_url)
    return psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="user",
        user="postgres",
        password="12345"
    )

# Define startup/shutdown logic here
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts
    conn = connect_DB()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS logindatausers (
            id SERIAL PRIMARY KEY,
            username VARCHAR(255) NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );
    """)
    conn.commit()
    cur.close()
    conn.close()
    
    yield  # The application runs while paused here
    # (Optional) Anything after yield runs on server shutdown

# Pass lifespan into FastAPI()
app = FastAPI(lifespan=lifespan)

FRONTEND_URL = os.getenv("FRONTEND_URL","http://localhost:5173").rstrip("/")

#Enable CORS for frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL,"http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#read api
@app.get("/read")
def read():
    conn = None
    cur = None

    try :
        conn = connect_DB()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        #Retrive query
        cur.execute("select username,email from logindatausers")
        data = cur.fetchall()
        return data
    
    except HTTPException :
         if conn :
              conn.rollback()
         raise

    except psycopg2.Error as db_err:
        if conn :
             conn.rollback()
        raise HTTPException (
             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
             detail=f"Database error : {str(db_err)}",
        )
    except Exception as err :
         if conn:
              conn.rollback()
              raise HTTPException (
             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
             detail=f"Internal Error: {str(err)}",
        )
    finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

#delete api
@app.delete("/del/{mailid}")
def delete_data(mailid:EmailStr):
    conn = None
    cur = None

    try:
        conn = connect_DB()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        #Delete Query
        cur.execute("delete from logindatausers where email = %s returning email", (mailid,))
        del_row = cur.fetchone()

        if not del_row:
             raise HTTPException(
                  status_code=status.HTTP_404_NOT_FOUND,
                  detail=f"User with email {mailid} not found"
             )
        conn.commit()
        return {"message":"User deleted successfully", "deleted email": del_row["email"]}
    except HTTPException :
         if conn :
              conn.rollback()
         raise
    except psycopg2.Error as db_err:
         if conn:
              conn.rollback()
         raise HTTPException(
             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
             detail= f"Internal Error : {str(db_err)}",
        )
    except Exception as err:
            if conn:
                conn.rollback()
            print("Unexpected error:", err)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Internal error: {str(err)}",
            )
    finally :
        if cur:
            cur.close()
        if conn:
            conn.close()

#Direct bcrypt hashing (No passlib version bug)
def hash_password(password: str) -> str:
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")             

#Add new user
#Request Schema
class AddUserSchema(BaseModel):
    username: str
    email: EmailStr
    password: str

@app.post("/add", status_code=status.HTTP_201_CREATED)
def addNew(data: AddUserSchema):
    print("Received payload:", data.model_dump())

    conn = None
    cur = None
    try:
        conn = connect_DB()
        cur = conn.cursor()

        #Check if email already registered
        cur.execute("SELECT id FROM logindatausers WHERE email = %s;", (data.email,))
        if cur.fetchone():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email is already registered",
            )

        # Hash password and insert record
        hashed_pwd = hash_password(data.password)
        cur.execute(
            """
            INSERT INTO logindatausers (username, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id, username, email;
            """,
            (data.username, data.email, hashed_pwd),
        )
        new_user = cur.fetchone()
        conn.commit()

        return {
            "status": "success",
            "message": "User registered successfully",
            "user": {"username": new_user[1], "email": new_user[2]},
        }

    except HTTPException:
        # Re-raise FastAPI HTTP exceptions (e.g. 400 Bad Request) so they return cleanly
        if conn:
            conn.rollback()
        raise

    except psycopg2.Error as db_err:
        if conn:
            conn.rollback()
        print("Database error:", db_err)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(db_err)}",
        )

    except Exception as err:
        if conn:
            conn.rollback()
        print("Unexpected error:", err)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(err)}",
        )

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

#Update user
class UpdateuserSchema(BaseModel):
    username:str
    email: EmailStr
    password: Optional[str] = None

@app.put("/update/{email}", status_code=status.HTTP_200_OK)
def update_user(email:EmailStr,data:UpdateuserSchema):
    conn = None
    cur  = None
    try:
        conn = connect_DB()
        cur = conn.cursor()

        #verify user exists
        cur.execute("select id from logindatausers where email = %s",(email,),)
        exist_user = cur.fetchone()
        if not exist_user :
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User Not Found"
            )
        #verify if email changed, new email is not already registered
        if data.email != email :
            cur.execute("select id from logindatausers where email = %s",(data.email,),)
            if cur.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="New email is already registerd to another user",
                )
        #update with or without password
        if data.password and data.password.strip():
            hashed_password = hash_password(data.password)
            cur.execute(
                """
                UPDATE logindatausers
                SET username = %s, email = %s, password_hash = %s
                WHERE email = %s
                RETURNING id, username, email;
                """,
                (data.username, data.email, hashed_password, email),
            )
        else:
            cur.execute(
                """
                UPDATE logindatausers
                SET username = %s, email = %s
                WHERE email = %s
                RETURNING id, username, email;
                """,
                (data.username, data.email, email),
            )

        updated_user = cur.fetchone()
        conn.commit()

        return {
            "status": "success",
            "message": "User updated successfully",
            "user": {"username": updated_user[1], "email": updated_user[2]},
        }

    except HTTPException :
        if conn:
            conn.rollback()
        raise

    except psycopg2.Error as db_err:
        if conn:
            conn.rollback()
        print("Database error:", db_err)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(db_err)}",
        )

    except Exception as err:
        if conn:
            conn.rollback()
        print("Unexpected error:", err)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal error: {str(err)}",
        )

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()