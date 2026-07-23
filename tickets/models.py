import uuid
from django.db import models
from django.contrib.auth.models import User

class Unit(models.Model):
    nama_unit = models.CharField(max_length=100)
    kode_unit = models.CharField(max_length=20, unique=True)
    deskripsi = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nama_unit

class ProfilAdmin(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profil')
    unit = models.ForeignKey(Unit, on_delete=models.SET_NULL, null=True, blank=True)
    is_superadmin = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} - {self.unit.nama_unit if self.unit else 'Superadmin'}"

class Tiket(models.Model):
    STATUS_CHOICES = [
        ('open', 'Baru'),
        ('process', 'Sedang Diproses'),
        ('replied', 'Menunggu Balasan Mahasiswa'),
        ('closed', 'Selesai'),
    ]

    nomor_tiket = models.CharField(max_length=20, unique=True, editable=False)
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE, related_name='tikets')
    nama_mahasiswa = models.CharField(max_length=100)
    nim = models.CharField(max_length=20)
    email_mahasiswa = models.EmailField()
    subjek = models.CharField(max_length=200)
    pesan_awal = models.TextField()
    lampiran = models.FileField(upload_to='lampiran_tiket/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.nomor_tiket:
            self.nomor_tiket = f"TKT-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.nomor_tiket} - {self.subjek}"

class PesanTiket(models.Model):
    PENGIRIM_CHOICES = [
        ('mahasiswa', 'Mahasiswa'),
        ('admin', 'Admin'),
    ]

    tiket = models.ForeignKey(Tiket, on_delete=models.CASCADE, related_name='pesan_list')
    pengirim = models.CharField(max_length=20, choices=PENGIRIM_CHOICES)
    pesan = models.TextField()
    lampiran = models.FileField(upload_to='lampiran_pesan/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)