from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from .forms import UserRegisterForm


def user_login(request):
    if request.user.is_authenticated:
        return redirect('search:home')
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect(request.GET.get('next', 'search:home'))
        else:
            messages.error(request, 'Usuario o contraseña incorrectos.')
    else:
        form = AuthenticationForm()
    return render(request, 'users/login.html', {'form': form})


def user_register(request):
    if request.user.is_authenticated:
        return redirect('search:home')
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Bienvenido, {user.username}!')
            return redirect('search:home')
    else:
        form = UserRegisterForm()
    return render(request, 'users/register.html', {'form': form})


def user_logout(request):
    logout(request)
    return redirect('users:login')


@login_required
def user_profile(request):
    from apps.search.models import MediaFile
    stats = {
        'total': MediaFile.objects.filter(user=request.user).count(),
        'images': MediaFile.objects.filter(user=request.user, media_type='image').count(),
        'audios': MediaFile.objects.filter(user=request.user, media_type='audio').count(),
        'videos': MediaFile.objects.filter(user=request.user, media_type='video').count(),
    }
    return render(request, 'users/profile.html', {'stats': stats})
