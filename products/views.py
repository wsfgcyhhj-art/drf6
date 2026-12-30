from rest_framework import serializers
from rest_framework.viewsets import ModelViewSet

from .models import Product
from .permissions import IsModerator, IsOwner


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ("id", "owner", "name", "price")
        read_only_fields = ("owner",)


class ProductViewSet(ModelViewSet):
    permission_classes = (IsModerator | IsOwner,)
    serializer_class = ProductSerializer
    queryset = Product.objects.order_by("id")

    def get_queryset(self):
        products = super().get_queryset()
        if self.action == "list" and not self.request.user.is_staff:
            return products.filter(owner=self.request.user)
        return products

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
