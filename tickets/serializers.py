from rest_framework import serializers
from .models import Unit, Tiket, PesanTiket

class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = '__all__'

class PesanTiketSerializer(serializers.ModelSerializer):
    lampiran_url = serializers.SerializerMethodField()

    class Meta:
        model = PesanTiket
        fields = ['id', 'pengirim', 'pesan', 'lampiran', 'lampiran_url', 'created_at']

    def get_lampiran_url(self, obj):
        if obj.lampiran:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.lampiran.url)
            return obj.lampiran.url
        return None

class TiketSerializer(serializers.ModelSerializer):
    unit_nama = serializers.ReadOnlyField(source='unit.nama_unit')
    pesan_list = PesanTiketSerializer(many=True, read_only=True)
    lampiran_url = serializers.SerializerMethodField()

    class Meta:
        model = Tiket
        fields = [
            'id', 'nomor_tiket', 'unit', 'unit_nama', 'nama_mahasiswa',
            'nim', 'email_mahasiswa', 'subjek', 'pesan_awal', 'lampiran',
            'lampiran_url', 'status', 'created_at', 'updated_at', 'pesan_list'
        ]

    def get_lampiran_url(self, obj):
        if obj.lampiran:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.lampiran.url)
            return obj.lampiran.url
        return None