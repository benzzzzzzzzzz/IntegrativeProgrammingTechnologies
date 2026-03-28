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
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.db.models import Q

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
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        posts = Post.objects.filter(
            Q(privacy='public') | Q(author=request.user)
        ).order_by('-created_at')
        serializer = PostSerializer(posts, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = PostSerializer(data=request.data)
        if serializer.is_valid():
            # FIX: Automatically set the author to the logged-in user
            serializer.save(author=request.user)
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
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    
    def get(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
            if post.privacy == 'private' and post.author != request.user:
                return Response({"error": "This post is private."}, status=status.HTTP_403_FORBIDDEN)
            
            serializer = PostSerializer(post)
            return Response(serializer.data)
        except Post.DoesNotExist:
            return Response({"error": "Not found"}, status=status.HTTP_404_NOT_FOUND)
    
    def delete(self, request, pk):
        """
        RBAC Logic: 
        1. If User is Admin -> Allow Delete
        2. If User is Author -> Allow Delete
        3. Otherwise -> 403 Forbidden
        """
        try:
            post = Post.objects.get(pk=pk)
            
            # The RBAC Check
            if request.user.role == 'admin' or post.author == request.user:
                post.delete()
                logger.info(f"Post {pk} deleted by {request.user.username}")
                return Response({"message": "Post deleted successfully"}, status=status.HTTP_204_NO_CONTENT)
            
            # If neither Admin nor Author
            #logger.warning(f"Unauthorized delete attempt on post {pk} by {request.user.username}")
            return Response(
                {"error": "You do not have permission to delete this post."}, 
                status=status.HTTP_403_FORBIDDEN
            )
            
        except Post.DoesNotExist:
            return Response({"error": "Post not found"}, status=status.HTTP_404_NOT_FOUND)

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
    authentication_classes = [TokenAuthentication] 

    @method_decorator(cache_page(60))
    def get(self, request):
        posts = Post.objects.filter(
            Q(privacy='public') | Q(author=request.user)
        ).order_by('-created_at')

        # Setup Pagination (10 posts per page)
        paginator = PageNumberPagination()
        paginator.page_size = 10
        
        result_page = paginator.paginate_queryset(posts, request)
        
        # Serialize the page of data
        serializer = PostSerializer(result_page, many=True)
        
        # Return paginated response (includes 'next' and 'previous' links)
        return paginator.get_paginated_response(serializer.data)

class CommentDetailView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        try:
            comment = Comment.objects.get(pk=pk)
            
            # RBAC Check: Is the user an Admin OR the person who wrote the comment?
            if request.user.role == 'admin' or comment.author == request.user:
                comment.delete()
                logger.info(f"Comment {pk} deleted by {request.user.username}")
                return Response({"message": "Comment deleted successfully"}, status=status.HTTP_204_NO_CONTENT)
            
            # If they are neither
            return Response(
                {"error": "You do not have permission to delete this comment."}, 
                status=status.HTTP_403_FORBIDDEN
            )
        except Comment.DoesNotExist:
            return Response({"error": "Comment not found"}, status=status.HTTP_404_NOT_FOUND)
