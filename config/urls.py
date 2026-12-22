from django.urls import path

from employees.views import login, logout
from health.views import health
from stock.views import (
    ProductDetail,
    ProductList,
    ReceiptCreate,
    StockLevelList,
    WithdrawalCreate,
)

urlpatterns = [
    path("health", health),
    path("login", login),
    path("logout", logout),
    path("products", ProductList.as_view()),
    path("products/<int:pk>", ProductDetail.as_view()),
    path("products/<int:pk>/receipts", ReceiptCreate.as_view()),
    path("products/<int:pk>/withdrawals", WithdrawalCreate.as_view()),
    path("stock-levels", StockLevelList.as_view()),
]
