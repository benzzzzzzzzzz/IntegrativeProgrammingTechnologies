from django.apps import AppConfig
from django.db.models.signals import post_migrate

class PostsConfig(AppConfig):
    name = 'posts'

def run_setup(sender, **kwargs):
    from django.contrib.auth import get_user_model
    from django.contrib.auth.models import Group
    User = get_user_model()

    # Create Group
    admin_group, _ = Group.objects.get_or_create(name="Admin")

    # Create Admin safely
    admin, created = User.objects.get_or_create(
        username='admin',
        defaults={'is_superuser': True, 'is_staff': True}
    )
    if created:
        admin.set_password('secure_password123')
        admin.save()
    
    admin.groups.add(admin_group)

class PostsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'posts'

    def ready(self):
        # This tells Django to run the setup ONLY after migrations are done
        post_migrate.connect(run_setup, sender=self)
