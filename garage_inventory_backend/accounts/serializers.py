from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Profile

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=6)

    # require garage name (prevents 403 later)
    garageName = serializers.CharField(max_length=120, allow_blank=False, required=True)

    role = serializers.ChoiceField(choices=Profile.Role.choices, required=False)

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email already registered.")
        return value

    def validate(self, attrs):
        chosen_role = attrs.get("role")
        is_first_user = not User.objects.exists()

        # Only the very first registered user can become admin via public registration
        if chosen_role == Profile.Role.ADMIN and not is_first_user:
            raise serializers.ValidationError({"role": "Admin role cannot be self-registered."})

        return attrs

    def create(self, validated_data):
        name = validated_data["name"].strip()
        email = validated_data["email"].strip().lower()
        password = validated_data["password"]
        garage_name = (validated_data.get("garageName") or "").strip()

        chosen_role = validated_data.get("role")
        is_first_user = not User.objects.exists()

        base = (email.split("@")[0] or "user")[:30]
        username = base
        i = 1
        while User.objects.filter(username=username).exists():
            i += 1
            username = f"{base[:25]}{i}"

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=name,
        )

        # Profile created by signal
        user.profile.garage_name = garage_name
        user.profile.role = chosen_role or (Profile.Role.ADMIN if is_first_user else Profile.Role.STAFF)
        user.profile.save(update_fields=["garage_name", "role"])

        return user


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Login with { email, password } instead of username.
    Adds role/email into token claims.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"] = serializers.EmailField()
        # remove username field from expected input
        self.fields.pop(self.username_field, None)

    def validate(self, attrs):
        email = (attrs.get("email") or "").strip().lower()
        password = attrs.get("password")

        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid credentials.")

        # feed username to parent serializer for actual auth check
        data = super().validate({self.username_field: user.username, "password": password})
        return data

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["email"] = user.email or ""
        token["role"] = getattr(getattr(user, "profile", None), "role", "staff")
        return token


class MeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    email = serializers.EmailField()
    name = serializers.CharField()
    role = serializers.CharField()
    garageName = serializers.CharField(allow_blank=True)