from django.shortcuts import get_object_or_404, render, redirect
from petstagram.main.helpers import get_profile, profile_required
from petstagram.main.models import Pet
from petstagram.main.forms import CreatePetForm, EditPetForm, DeletePetForm


def pet_action(request, form_class, success_url, instance, template_name):
    if request.method == 'POST':
        # create form with post
        form = form_class(request.POST, instance=instance)
        if form.is_valid():
            form.save()
            return redirect(success_url)
    else:
        # create empty form
        form = form_class(instance=instance)

    context = {
        'form': form,
        'pet': instance,
    }
    return render(request, template_name, context)


@profile_required
def create_pet(request):
    return pet_action(request, CreatePetForm, 'profile details', Pet(user_profile=get_profile()), 'pet_create.html')


def edit_pet(request, pk):
    return pet_action(request, EditPetForm, 'profile details', get_object_or_404(Pet, pk=pk), 'pet_edit.html')


def delete_pet(request, pk):
    return pet_action(request, DeletePetForm, 'profile details', get_object_or_404(Pet, pk=pk), 'pet_delete.html')
