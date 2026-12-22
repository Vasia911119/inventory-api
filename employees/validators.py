from django.core.exceptions import ValidationError


class UsernameInPasswordValidator:
    """Reject a password that contains the username.

    Django's UserAttributeSimilarityValidator compares whole strings, so it
    never rejects a password of 12 or more characters for a username of 6 or
    fewer.
    """

    # A shorter username appears in unrelated passwords by chance.
    min_username_length = 3

    def validate(self, password, user=None):
        if user is None:
            return
        username = user.get_username().lower()
        if len(username) >= self.min_username_length and username in password.lower():
            raise ValidationError("The password is too similar to the username.")

    def get_help_text(self):
        return "Your password can't contain your username."
