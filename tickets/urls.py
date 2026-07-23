from django.urls import path
from . import views

urlpatterns = [
    # Akses Mahasiswa
    path('units/', views.daftar_unit),
    path('submit/', views.submit_tiket),
    path('cek/<str:nomor_tiket>/', views.cek_tiket),
    
    # Akses Admin & Superadmin
    path('login/', views.login_api),
    path('admin/tickets/', views.admin_tickets),
    path('admin/tickets/<str:nomor_tiket>/update/', views.update_tiket),
    path('admin/reports/', views.laporan_tiket),
    
    # Fitur Tambahan Superadmin (Tambah Unit & Staff)
    path('admin/units/add/', views.tambah_unit),
    path('admin/staff/add/', views.tambah_staff),
]