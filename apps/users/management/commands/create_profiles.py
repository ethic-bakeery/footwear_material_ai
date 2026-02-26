"""
Management Command: Create Missing User Profiles
Location: apps/users/management/commands/create_profiles.py

Run this to create profiles for existing users
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.users.models import UserProfile


class Command(BaseCommand):
    help = 'Create UserProfile for all users who don\'t have one'
    
    def handle(self, *args, **options):
        users_without_profile = []
        
        for user in User.objects.all():
            if not hasattr(user, 'profile'):
                UserProfile.objects.create(user=user)
                users_without_profile.append(user.username)
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Created profile for {user.username}')
                )
        
        if users_without_profile:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nCreated {len(users_without_profile)} profile(s)'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS('All users already have profiles!')
            )