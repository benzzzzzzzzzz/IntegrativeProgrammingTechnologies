from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, serializers
from django.contrib.auth import authenticate, get_user_model
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication

from .models import Post, Comment, Like
from .serializers import UserSerializer, PostSerializer, CommentSerializer
from .permissions import IsPostAuthor
from singletons.logger_singleton import LoggerSingleton
from django.contrib.auth import get_user_model
from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
from allauth.socialaccount.providers.oauth2.client import OAuth2Client
from dj_rest_auth.registration.views import SocialLoginView
from django.core.paginator import Paginator
from rest_framework.pagination import PageNumberPagination

User = get_user_model()

class UserListCreate(APIView):
    def get(self, request):
        users = User.objects.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class PostListCreate(APIView):
    def get(self, request):
        posts = Post.objects.all()
        serializer = PostSerializer(posts, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = PostSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CommentListCreate(APIView):
    def get(self, request):
        comments = Comment.objects.all()
        serializer = CommentSerializer(comments, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = CommentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class PostDetailView(APIView):
    permission_classes = [IsAuthenticated, IsPostAuthor]
    def get(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
            self.check_object_permissions(request, post)
            return Response({"content": post.content})
        except Post.DoesNotExist:
            return Response({"error": "Not found"}, status=status.HTTP_404_NOT_FOUND)

class ProtectedView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return Response({"message": "Authenticated!"})
    
logger = LoggerSingleton().get_logger()
logger.info("API initialized successfully.")

class PostLikeView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
            # Check if user already liked the post
            like, created = Like.objects.get_or_create(user=request.user, post=post)
            
            if not created:
                # If already exists, we "unlike" it (optional toggle behavior)
                like.delete()
                logger.info(f"User {request.user.id} unliked post {pk}")
                return Response({"message": "Post unliked"}, status=status.HTTP_200_OK)

            logger.info(f"User {request.user.id} liked post {pk}")
            return Response({"message": "Post liked"}, status=status.HTTP_201_CREATED)
        except Post.DoesNotExist:
            return Response({"error": "Post not found"}, status=status.HTTP_404_NOT_FOUND)

class PostCommentView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    # POST /posts/{id}/comment
    def post(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
            # Injecting post ID and current user into the serializer data
            data = request.data.copy()
            data['post'] = post.id
            data['author'] = request.user.id
            
            serializer = CommentSerializer(data=data)
            if serializer.is_valid():
                serializer.save()
                logger.info(f"Comment created on post {pk} by user {request.user.id}")
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Post.DoesNotExist:
            return Response({"error": "Post not found"}, status=status.HTTP_404_NOT_FOUND)

    # GET /posts/{id}/comments
    def get(self, request, pk):
        comments = Comment.objects.filter(post_id=pk)
        serializer = CommentSerializer(comments, many=True)
        return Response(serializer.data)

class GoogleLogin(SocialLoginView):
    adapter_class = GoogleOAuth2Adapter
    callback_url = "https://127.0.0.1:8000/accounts/google/login/callback/" # Your frontend URL
    client_class = OAuth2Client

class FeedPagination(PageNumberPagination):
    page_size = 10  # Number of posts per page
    page_size_query_param = 'page_size'
    max_page_size = 100

class NewsFeedView(APIView):
    permission_classes = [IsAuthenticated]
    # If you use JWT for Google login, keep this consistent with your other views
    authentication_classes = [TokenAuthentication] 

    def get(self, request):
        # 1. Fetch posts sorted by newest first (-created_at)
        # Ensure your Post model has a 'created_at' field!
        posts = Post.objects.all().order_by('-created_at')

        # 2. Setup Pagination (10 posts per page)
        paginator = PageNumberPagination()
        paginator.page_size = 10
        
        result_page = paginator.paginate_queryset(posts, request)
        
        # 3. Serialize the page of data
        serializer = PostSerializer(result_page, many=True)
        
        # 4. Return paginated response (includes 'next' and 'previous' links)
        return paginator.get_paginated_response(serializer.data)

