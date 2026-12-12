"""Serializers for Module B (Emergency First-Aid Library)."""
from rest_framework import serializers
from core.models import FirstAidGuide, FirstAidStep


class FirstAidStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = FirstAidStep
        fields = ["step_id", "sequence_no", "instruction", "avoid_note"]


class FirstAidGuideSerializer(serializers.ModelSerializer):
    steps = FirstAidStepSerializer(many=True, read_only=True)
    alternate_language_guide_id = serializers.SerializerMethodField()

    class Meta:
        model = FirstAidGuide
        fields = [
            "guide_id",
            "title",
            "category",
            "language",
            "warning",
            "emergency_help_note",
            "illustration_key",
            "review_date",
            "version",
            "review_status",
            "alternate_language_guide_id",
            "steps",
        ]

    def get_alternate_language_guide_id(self, obj):
        alt_lang = "hi" if obj.language == "en" else "en"
        return (
            FirstAidGuide.objects.filter(
                category=obj.category,
                language=alt_lang,
                review_status="approved",
            )
            .order_by("-review_date", "-guide_id")
            .values_list("guide_id", flat=True)
            .first()
        )


class FirstAidStepInputSerializer(serializers.Serializer):
    sequence_no = serializers.IntegerField(min_value=1)
    instruction = serializers.CharField(trim_whitespace=True)
    avoid_note = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class FirstAidGuideWriteSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200, trim_whitespace=True)
    category = serializers.ChoiceField(
        choices=[
            "burns",
            "bleeding",
            "choking",
            "cardiac_arrest",
            "stroke",
            "seizures",
            "poisoning",
            "injuries",
        ]
    )
    language = serializers.ChoiceField(choices=["en", "hi"], default="en")
    warning = serializers.CharField(trim_whitespace=True)
    emergency_help_note = serializers.CharField(trim_whitespace=True)
    illustration_key = serializers.CharField(max_length=80, required=False, allow_blank=True, allow_null=True)
    review_date = serializers.DateField()
    version = serializers.CharField(max_length=20, default="1.0")
    review_status = serializers.ChoiceField(choices=["approved", "draft"], default="approved")
    steps = FirstAidStepInputSerializer(many=True, min_length=1)
