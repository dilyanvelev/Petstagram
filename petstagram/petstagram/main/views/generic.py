from django.shortcuts import render

from petstagram.main.helpers import get_profile, profile_required
from petstagram.main.models import PetPhoto


def show_home(request):
    print(request)
    context = {
        'hide_additional_nav_items': True,
    }
    return render(request, 'home_page.html', context)


@profile_required
def show_dashboard(request):
    print(request)
    profile = get_profile()
    pet_photos = (set
                  (PetPhoto.objects.prefetch_related('tagged_pets').filter(tagged_pets__user_profile=profile)))
    context = {
        'pet_photos': pet_photos,
    }
    return render(request, 'dashboard.html', context)
