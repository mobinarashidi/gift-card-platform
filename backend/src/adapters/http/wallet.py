from typing import Callable
from uuid import UUID

from fastapi import APIRouter, Depends

from application.usecases.wallet import DEMO_TOP_UP_AMOUNT, Wallet
from domain.identity import UserAccount
from domain.wallet import WalletAccount


def create_wallet_router(
    wallet: Wallet, current_user: Callable[..., UserAccount]
) -> APIRouter:
    router = APIRouter(prefix="/wallet", tags=["wallet"])
    owner = Depends(current_user)

    def details(account: WalletAccount) -> dict[str, int]:
        return {"balance": account.balance, "demo_top_up_amount": DEMO_TOP_UP_AMOUNT}

    @router.get("")
    def get_wallet(user: UserAccount = owner) -> dict[str, int]:
        return details(wallet.get_account(user.id))

    @router.put("/demo-top-ups/{request_id}")
    def top_up(request_id: UUID, user: UserAccount = owner) -> dict[str, int]:
        return details(wallet.top_up_demo(user.id, str(request_id)))

    return router
