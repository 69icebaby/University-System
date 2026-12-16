from rest_framework.permissions import SAFE_METHODS


class ReadWriteSerializerMixin:
    read_serializer_class = None
    write_serializer_class = None
    read_actions = set()

    def get_serializer_class(self):
        if (
            self.request.method in SAFE_METHODS
            or self.action in self.read_actions
        ):
            return self.read_serializer_class or self.serializer_class

        return self.write_serializer_class or self.serializer_class
