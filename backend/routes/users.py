from fastapi import APIRouter, HTTPException

from database import get_connection

router = APIRouter(tags=["users"])




@router.get("/get_users")
def get_users():

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT U_id, name, email, phone
            FROM users
            ORDER BY U_id;
            """
        )
        rows = cur.fetchall()

    if not rows:
        raise HTTPException(status_code=404, detail="Users not found.")

    return [
        {
            "U_id": row[0],
            "username": row[1],
            "email": row[2],
            "phonenumber": row[3],
        }
        for row in rows
    ]
        
