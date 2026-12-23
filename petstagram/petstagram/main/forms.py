from datetime import date

from django import forms
from django.core.exceptions import ValidationError

from petstagram.main.helpers import BootstrapFormMixin, DisabledFieldsFormMixin
from petstagram.main.models import Profile, PetPhoto, Pet


class DatePickerInput(forms.DateInput):
    input_type = 'date'

    def __init__(self, attrs=None):
        # the browser date picker requires ISO values
        super().__init__(attrs=attrs, format='%Y-%m-%d')


class CreateProfileForm(BootstrapFormMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._init_bootstrap_form_controls()

    class Meta:
        model = Profile
        fields = ('first_name', 'last_name', 'picture')
        widgets = {
            'first_name': forms.TextInput(
                attrs={
                    'placeholder': 'Enter first name',
                }
            ),
            'last_name': forms.TextInput(
                attrs={
                    'placeholder': 'Enter last name',
                }
            ),
            'picture': forms.TextInput(
                attrs={
                    'placeholder': 'Enter URL',
                }
            ),
        }


class EditProfileForm(BootstrapFormMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._init_bootstrap_form_controls()
        if not self.instance.gender:
            self.initial['gender'] = Profile.DO_NOT_SHOW

    class Meta:
        model = Profile
        fields = '__all__'
        widgets = {
            'first_name': forms.TextInput(
                attrs={
                    'placeholder': 'Enter first name',
                }
            ),
            'last_name': forms.TextInput(
                attrs={
                    'placeholder': 'Enter last name',
                }
            ),
            'picture': forms.TextInput(
                attrs={
                    'placeholder': 'Enter URL',
                }
            ),

            'email': forms.EmailInput(
                attrs={
                    'placeholder': 'Enter email',
                }
            ),

            'description': forms.Textarea(
                attrs={
                    'placeholder': 'Enter description',
                    'rows': 3,
                }
            ),
            'date_of_birth': DatePickerInput(
                attrs={
                    'min': '1920-01-01',
                }
            )

        }


class DeleteProfileForm(forms.ModelForm):
    def save(self, commit=True):
        pets = list(self.instance.pet_set.all())
        for pet_photo in PetPhoto.objects.filter(tagged_pets__in=pets).distinct():
            pet_photo.delete()
        self.instance.delete()
        return self.instance

    class Meta:
        model = Profile
        fields = ()


class PetValidationMixin:
    def clean_name(self):
        # user_profile is not a form field, so Django skips the unique_together check
        name = self.cleaned_data['name']
        pets = Pet.objects.filter(user_profile=self.instance.user_profile, name=name)
        if pets.exclude(pk=self.instance.pk).exists():
            raise ValidationError('You already have a pet with this name')
        return name

    def clean_date_of_birth(self):
        date_of_birth = self.cleaned_data['date_of_birth']
        if date_of_birth and date_of_birth > date.today():
            raise ValidationError('Date of birth cannot be in the future')
        return date_of_birth


class CreatePetForm(PetValidationMixin, BootstrapFormMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._init_bootstrap_form_controls()

    class Meta:
        model = Pet
        fields = ('name', 'type', 'date_of_birth')
        widgets = {
            'name': forms.TextInput(
                attrs={
                    'placeholder': 'Enter pet name'
                }
            ),
            'date_of_birth': DatePickerInput(),
        }


class EditPetForm(PetValidationMixin, BootstrapFormMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._init_bootstrap_form_controls()



    class Meta:
        model = Pet
        exclude = ('user_profile',)
        widgets = {
            'date_of_birth': DatePickerInput(),
        }


class DeletePetForm(BootstrapFormMixin, DisabledFieldsFormMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._init_bootstrap_form_controls()
        self._init_disabled_fields()

    def save(self, commit=True):
        self.instance.delete()
        return self.instance

    class Meta:
        model = Pet
        exclude = ('user_profile',)
        widgets = {
            'date_of_birth': DatePickerInput(),
        }


class CreatePetPhotoForm(BootstrapFormMixin, forms.ModelForm):
    def __init__(self, *args, profile, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tagged_pets'].queryset = profile.pet_set.all()
        self._init_bootstrap_form_controls()

    class Meta:
        model = PetPhoto
        fields = ('photo', 'description', 'tagged_pets')
        widgets = {
            'description': forms.Textarea(
                attrs={
                    'placeholder': 'Enter description',
                    'rows': 3,
                }
            ),
        }


class EditPetPhotoForm(CreatePetPhotoForm):
    class Meta(CreatePetPhotoForm.Meta):
        fields = ('description', 'tagged_pets')
