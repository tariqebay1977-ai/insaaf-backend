from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsOwnerOrReadOnly(BasePermission):
    """Allow write access only to the object's owner."""
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return obj.author == request.user or obj.user == request.user


class IsOwner(BasePermission):
    """Only the owner can access."""
    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, 'author', None) or getattr(obj, 'user', None) or getattr(obj, 'sender', None)
        return owner == request.user


class IsVerifiedUser(BasePermission):
    """Only verified users."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_verified)
