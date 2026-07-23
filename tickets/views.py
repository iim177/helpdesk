from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core.mail import send_mail

# IMPORT TAMBAHAN UNTUK JWT (Digunakan di custom login)
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Unit, Tiket, PesanTiket, ProfilAdmin
from .serializers import UnitSerializer, TiketSerializer

# ================= 1. AREA MAHASISWA (TIDAK DIKUNCI) =================

@api_view(['GET'])
def daftar_unit(request):
    units = Unit.objects.all()
    return Response(UnitSerializer(units, many=True).data)

@api_view(['POST'])
@parser_classes([MultiPartParser, FormParser, JSONParser])
def submit_tiket(request):
    serializer = TiketSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        tiket = serializer.save()
        try:
            send_mail(
                f"[Helpdesk] Tiket: {tiket.nomor_tiket}",
                f"Halo {tiket.nama_mahasiswa}, Tiket Anda berhasil dibuat dengan nomor {tiket.nomor_tiket}.",
                'helpdesk@kampus.ac.id', [tiket.email_mahasiswa], fail_silently=True,
            )
        except Exception as e:
            print(f"Gagal mengirim email: {e}")
            
        return Response({"pesan": "Berhasil", "nomor_tiket": tiket.nomor_tiket}, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
def cek_tiket(request, nomor_tiket):
    try:
        tiket = Tiket.objects.get(nomor_tiket=nomor_tiket)
        return Response(TiketSerializer(tiket, context={'request': request}).data)
    except Tiket.DoesNotExist:
        return Response({"error": "Tiket tidak ditemukan"}, status=status.HTTP_404_NOT_FOUND)


# ================= 2. AREA ADMIN / SUPERADMIN (DIKUNCI JWT) =================

@api_view(['POST'])
def login_api(request):
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(username=username, password=password)
    
    if user:
        is_super = user.is_superuser
        unit_id = None
        
        try:
            if user.profil.is_superadmin:
                is_super = True
            elif user.profil.unit:
                unit_id = user.profil.unit.id
        except:
            pass

        peran = "superadmin" if is_super else "admin_unit"
        
        # GENERATE JWT TOKEN SECARA MANUAL UNTUK USER YANG BERHASIL LOGIN
        refresh = RefreshToken.for_user(user)
        
        return Response({
            "message": "Login Sukses",
            "peran": peran,
            "unit_id": unit_id,
            "username": user.username,
            "refresh": str(refresh),               # Token untuk refresh sesi
            "access": str(refresh.access_token)    # Token akses utama
        })
    return Response({"error": "Username/Password salah!"}, status=401)

@api_view(['GET'])
@permission_classes([IsAuthenticated]) # <--- GEMBOK KEAMANAN
def admin_tickets(request):
    unit_id = request.GET.get('unit_id')
    status_filter = request.GET.get('status')
    
    tiket_qs = Tiket.objects.all()
    
    if unit_id and unit_id != "null":
        tiket_qs = tiket_qs.filter(unit_id=unit_id)
        
    if status_filter and status_filter != 'all':
        tiket_qs = tiket_qs.filter(status=status_filter)
        
    return Response(TiketSerializer(tiket_qs, many=True, context={'request': request}).data)

@api_view(['POST'])
@permission_classes([IsAuthenticated]) # <--- GEMBOK KEAMANAN
@parser_classes([MultiPartParser, FormParser, JSONParser])
def update_tiket(request, nomor_tiket):
    try:
        tiket = Tiket.objects.get(nomor_tiket=nomor_tiket)
        
        status_baru = request.data.get('status')
        if status_baru:
            tiket.status = status_baru
            tiket.save()
            
        pesan_balasan = request.data.get('pesan_balasan')
        lampiran = request.FILES.get('lampiran')
        
        if pesan_balasan or lampiran:
            pengirim_type = request.data.get('pengirim', 'admin')
            PesanTiket.objects.create(
                tiket=tiket, 
                pengirim=pengirim_type, 
                pesan=pesan_balasan or '',
                lampiran=lampiran
            )
            
        return Response({"message": "Tiket berhasil diupdate"})
    except Tiket.DoesNotExist:
        return Response({"error": "Tiket tidak ditemukan"}, status=404)

@api_view(['GET'])
@permission_classes([IsAuthenticated]) # <--- GEMBOK KEAMANAN
def laporan_tiket(request):
    unit_id = request.GET.get('unit_id')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    status_filter = request.GET.get('status')
    
    tiket_qs = Tiket.objects.all()
    if unit_id and unit_id != "null":
        tiket_qs = tiket_qs.filter(unit_id=unit_id)
    if status_filter and status_filter != 'all':
        tiket_qs = tiket_qs.filter(status=status_filter)
    if start_date and end_date:
        tiket_qs = tiket_qs.filter(created_at__date__range=[start_date, end_date])
        
    total = tiket_qs.count()
    open_count = tiket_qs.filter(status='open').count()
    process_count = tiket_qs.filter(status='process').count()
    replied_count = tiket_qs.filter(status='replied').count()
    closed_count = tiket_qs.filter(status='closed').count()
    
    return Response({
        "total": total,
        "open": open_count,
        "process": process_count,
        "replied": replied_count,
        "closed": closed_count,
        "data": TiketSerializer(tiket_qs, many=True, context={'request': request}).data
    })

# ================= 3. KHUSUS SUPERADMIN (TAMBAH DATA) =================

@api_view(['POST'])
@permission_classes([IsAuthenticated]) # <--- GEMBOK KEAMANAN
def tambah_unit(request):
    nama_unit = request.data.get('nama_unit')
    kode_unit = request.data.get('kode_unit')
    deskripsi = request.data.get('deskripsi', '')

    if not nama_unit or not kode_unit:
        return Response({"error": "Nama dan Kode Unit wajib diisi!"}, status=status.HTTP_400_BAD_REQUEST)

    if Unit.objects.filter(kode_unit=kode_unit.upper()).exists():
        return Response({"error": f"Kode Unit '{kode_unit}' sudah digunakan!"}, status=status.HTTP_400_BAD_REQUEST)

    unit = Unit.objects.create(
        nama_unit=nama_unit, 
        kode_unit=kode_unit.upper(), 
        deskripsi=deskripsi
    )
    return Response({"message": f"Unit '{unit.nama_unit}' berhasil ditambahkan!"}, status=status.HTTP_201_CREATED)

@api_view(['POST'])
@permission_classes([IsAuthenticated]) # <--- GEMBOK KEAMANAN
def tambah_staff(request):
    username = request.data.get('username')
    password = request.data.get('password')
    unit_id = request.data.get('unit_id')

    if not username or not password or not unit_id:
        return Response({"error": "Username, Password, dan Unit wajib diisi!"}, status=status.HTTP_400_BAD_REQUEST)

    if User.objects.filter(username=username).exists():
        return Response({"error": f"Username '{username}' sudah terdaftar!"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        unit = Unit.objects.get(id=unit_id)
    except Unit.DoesNotExist:
        return Response({"error": "Unit tidak ditemukan!"}, status=status.HTTP_404_NOT_FOUND)

    user = User.objects.create_user(username=username, password=password)
    ProfilAdmin.objects.create(user=user, unit=unit, is_superadmin=False)

    return Response({"message": f"Staff '{username}' berhasil didaftarkan untuk Unit '{unit.nama_unit}'!"}, status=status.HTTP_201_CREATED)