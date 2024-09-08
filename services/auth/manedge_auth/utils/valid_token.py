async def verify_token(*args, **kwargs):
    ...
    # user = await Owner.get(payload["sub"])
    # if not user or user.disabled:
    #     raise HTTPException(status_code=403, detail="User no longer exists or is disabled")
