from django.db.models import F
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.http import require_POST

from petstagram.main.forms import CreatePetPhotoForm, EditPetPhotoForm
from petstagram.main.helpers import get_profile, profile_required
from petstagram.main.models import PetPhoto


def show_pet_photo_details(request, pk):
    context = {
        'pet_photo': get_object_or_404(PetPhoto, pk=pk),
    }
    return render(request, 'photo_details.html', context)


@require_POST
def like_pet_photo(request, pk):
    pet_photo = get_object_or_404(PetPhoto, pk=pk)
    PetPhoto.objects.filter(pk=pet_photo.pk).update(likes=F('likes') + 1)
    return redirect('pet photo details', pk)


def pet_photo_action(request, form_class, instance, template_name):
    profile = get_profile()
    if request.method == 'POST':
        form = form_class(request.POST, request.FILES, instance=instance, profile=profile)
        if form.is_valid():
            pet_photo = form.save()
            return redirect('pet photo details', pet_photo.pk)
    else:
        form = form_class(instance=instance, profile=profile)

    context = {
        'form': form,
        'pet_photo': instance,
        'has_pets': profile.pet_set.exists(),
    }
    return render(request, template_name, context)


@profile_required
def create_pet_photo(request):
    return pet_photo_action(request, CreatePetPhotoForm, PetPhoto(), 'photo_create.html')


@profile_required
def edit_pet_photo(request, pk):
    return pet_photo_action(request, EditPetPhotoForm, get_object_or_404(PetPhoto, pk=pk), 'photo_edit.html')


def delete_pet_photo(request, pk):
    pet_photo = get_object_or_404(PetPhoto, pk=pk)
    if request.method == 'POST':
        pet_photo.delete()
        return redirect('dashboard')
    return render(request, 'photo_delete.html', {'pet_photo': pet_photo})
