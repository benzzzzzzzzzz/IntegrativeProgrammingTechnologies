from django.urls import path
from .views import UserListCreate, PostListCreate, CommentListCreate, CommentDetailView
from .views import GoogleLogin, PostListCreate

from django.urls import path
from posts.views import NewsFeedView

from .views import (
    UserListCreate, 
    PostListCreate, 
    PostDetailView,
    PostLikeView,      # New
    PostCommentView,   # New
    ProtectedView,
    GoogleLogin
)

urlpatterns = [
    path('users/', UserListCreate.as_view(), name='user-list-create'),
    path('', PostListCreate.as_view(), name='post-list-create'), # GET /posts/
    path('comments/', CommentListCreate.as_view(), name='comment-list-create'),
    path('<int:pk>/', PostDetailView.as_view(), name='post-detail'),
    path('<int:pk>/like/', PostLikeView.as_view(), name='post-like'), # POST /posts/1/like/
    path('<int:pk>/comment/', PostCommentView.as_view(), name='post-comment-create'), # POST /posts/1/comment/
    path('<int:pk>/comments/', PostCommentView.as_view(), name='post-comment-list'), # GET /posts/1/comments/
    path('protected/', ProtectedView.as_view(), name='protected-view'),
    path('feed/', NewsFeedView.as_view(), name='news-feed'),
    path('comments/<int:pk>/', CommentDetailView.as_view(), name='comment-detail'),
]
