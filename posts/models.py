from django.conf import settings
from django.db import models
from django.contrib.auth.models import AbstractUser, Group, Permission

# 1. CUSTOM USER MODEL
class User(AbstractUser):
    ADMIN = 'admin'
    USER = 'user'
    GUEST = 'guest'
    
    ROLE_CHOICES = [
        (ADMIN, 'Admin'),
        (USER, 'User'),
        (GUEST, 'Guest'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=USER)

    # These related_names prevent the "Reverse accessor clash" errors
    # FEATURE: Assignment Logic needs a relationship
    # We use 'self' to allow users to follow each other
    followers = models.ManyToManyField('self', symmetrical=False, related_name='following', blank=True)
    groups = models.ManyToManyField(Group, related_name='posts_user_groups', blank=True)
    user_permissions = models.ManyToManyField(Permission, related_name='posts_user_permissions', blank=True)

class Task(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_tasks")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_tasks")
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Task: {self.title} (Assigned to: {self.assigned_to})"

class Post(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='posts', on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    # FEATURE: Sharing Tasks as Posts
    shared_task = models.ForeignKey(Task, on_delete=models.SET_NULL, null=True, blank=True, related_name='shared_posts')
    
    # Privacy Settings for RBAC/Privacy task
    PUBLIC = 'public'
    PRIVATE = 'private'
    PRIVACY_CHOICES = [
        (PUBLIC, 'Public'),
        (PRIVATE, 'Private'),
    ]
    privacy = models.CharField(max_length=10, choices=PRIVACY_CHOICES, default=PUBLIC)

    def __str__(self):
        return f"Post by {self.author.username} at {self.created_at} ({self.privacy})"

# 3. COMMENT MODEL
class Comment(models.Model):
    text = models.TextField()
    author = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='comments', on_delete=models.CASCADE)
    post = models.ForeignKey(Post, related_name='comments', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.author.username} on Post {self.post.id}"

# 4. LIKE MODEL
class Like(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, related_name='likes', on_delete=models.CASCADE)
    post = models.ForeignKey(Post, related_name='likes', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'post'], name='unique_user_post_like')
        ]

    def __str__(self):
        return f"{self.user.username} liked Post {self.post.id}"





    

