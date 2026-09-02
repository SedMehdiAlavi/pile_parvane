class OrganizationScopedQuerysetMixin:
    organization_lookup = "organization_id"

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if not user.is_authenticated:
            return queryset.none()

        if user.is_superuser:
            return queryset

        organization_id = getattr(
            user,
            "organization_id",
            None,
        )

        if organization_id is None:
            return queryset.none()

        return queryset.filter(
            **{
                self.organization_lookup: organization_id,
            }
        )