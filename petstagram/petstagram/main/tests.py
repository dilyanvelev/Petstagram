import datetime
import io
import shutil
import tempfile
from pathlib import Path

from PIL import Image
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from petstagram.main.models import Pet, PetPhoto, Profile
from petstagram.main.validators import ValidateFileMaxSizeInMb


def image_file():
    buffer = io.BytesIO()
    Image.new('RGB', (10, 10)).save(buffer, 'PNG')
    return SimpleUploadedFile('pet.png', buffer.getvalue(), content_type='image/png')


class PetstagramTestCase(TestCase):
    def setUp(self):
        media_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media_root)
        media_settings = override_settings(MEDIA_ROOT=media_root)
        media_settings.enable()
        self.addCleanup(media_settings.disable)

        self.profile = Profile.objects.create(
            first_name='Test', last_name='User', picture='https://example.com/me.png', gender=Profile.MALE)
        self.pet = Pet.objects.create(name='Rex', type=Pet.DOG, user_profile=self.profile)

    def create_photo(self):
        pet_photo = PetPhoto.objects.create(photo=image_file(), description='Nice dog')
        pet_photo.tagged_pets.add(self.pet)
        return pet_photo


class PetPhotoTests(PetstagramTestCase):
    def test_create(self):
        response = self.client.post(reverse('create pet photo'), {
            'photo': image_file(), 'description': 'Hi', 'tagged_pets': [self.pet.pk]})

        pet_photo = PetPhoto.objects.get()
        self.assertRedirects(response, reverse('pet photo details', args=[pet_photo.pk]))
        self.assertEqual([self.pet], list(pet_photo.tagged_pets.all()))
        self.assertTrue(Path(pet_photo.photo.path).exists())

    def test_create_requires_tagged_pet(self):
        response = self.client.post(reverse('create pet photo'), {'photo': image_file()})

        self.assertIn('tagged_pets', response.context['form'].errors)
        self.assertFalse(PetPhoto.objects.exists())

    def test_create_without_pets_links_to_add_pet(self):
        self.pet.delete()
        self.assertContains(self.client.get(reverse('create pet photo')), 'Add a pet first')

    def test_details_shows_image_and_pet(self):
        pet_photo = self.create_photo()
        response = self.client.get(reverse('pet photo details', args=[pet_photo.pk]))

        self.assertContains(response, f'src="{pet_photo.photo.url}"')
        self.assertContains(response, 'Rex')

    def test_edit(self):
        pet_photo = self.create_photo()
        url = reverse('edit pet photo', args=[pet_photo.pk])
        self.assertContains(self.client.get(url), 'Nice dog')
        self.client.post(url, {'description': 'Changed', 'tagged_pets': [self.pet.pk]})

        pet_photo.refresh_from_db()
        self.assertEqual('Changed', pet_photo.description)
        self.assertTrue(pet_photo.photo)

    def test_delete_only_on_post_and_removes_file(self):
        pet_photo = self.create_photo()
        path = Path(pet_photo.photo.path)
        url = reverse('delete pet photo', args=[pet_photo.pk])

        self.client.get(url)
        self.assertTrue(PetPhoto.objects.exists())

        self.assertRedirects(self.client.post(url), reverse('dashboard'))
        self.assertFalse(PetPhoto.objects.exists())
        self.assertFalse(path.exists())

    def test_like_only_on_post(self):
        pet_photo = self.create_photo()
        url = reverse('like pet photo', args=[pet_photo.pk])
        self.assertEqual(405, self.client.get(url).status_code)
        self.client.post(url)

        pet_photo.refresh_from_db()
        self.assertEqual(1, pet_photo.likes)

    def test_max_file_size(self):
        class Upload:
            size = 5 * 1024 * 1024 + 1

        class Value:
            file = Upload

        with self.assertRaises(ValidationError):
            ValidateFileMaxSizeInMb(5)(Value)
        validators = PetPhoto._meta.get_field('photo').validators
        self.assertTrue(any(isinstance(v, ValidateFileMaxSizeInMb) for v in validators))


class PetTests(PetstagramTestCase):
    def post_pet(self, **data):
        return self.client.post(reverse('create pet'), {'name': 'Tom', 'type': Pet.CAT, **data})

    def test_invalid_birth_dates_are_rejected(self):
        tomorrow = datetime.date.today() + datetime.timedelta(days=1)
        for value in ('1800-01-01', tomorrow.isoformat()):
            with self.subTest(value):
                self.assertIn('date_of_birth', self.post_pet(date_of_birth=value).context['form'].errors)

    def test_duplicate_name_is_rejected(self):
        self.assertIn('name', self.post_pet(name='Rex').context['form'].errors)

    def test_edit_can_keep_name(self):
        response = self.client.post(reverse('edit pet', args=[self.pet.pk]), {'name': 'Rex', 'type': Pet.CAT})
        self.assertRedirects(response, reverse('profile details'))

    def test_date_picker_is_prefilled(self):
        self.pet.date_of_birth = datetime.date(2019, 4, 2)
        self.pet.save()
        response = self.client.get(reverse('edit pet', args=[self.pet.pk]))
        self.assertContains(response, 'type="date" name="date_of_birth" value="2019-04-02"')

    def test_age(self):
        today = datetime.date.today()
        self.pet.date_of_birth = datetime.date(today.year - 3, 1, 1)
        self.assertEqual(3, self.pet.age)


class ProfileTests(PetstagramTestCase):
    def test_edit_keeps_gender(self):
        response = self.client.get(reverse('edit profile'))
        self.assertEqual(Profile.MALE, response.context['form']['gender'].value())

    def test_details_shows_profile_picture(self):
        self.assertContains(self.client.get(reverse('profile details')), self.profile.picture)

    def test_delete_removes_pets_and_photos(self):
        path = Path(self.create_photo().photo.path)
        self.assertRedirects(self.client.post(reverse('delete profile')), reverse('index'))
        self.assertFalse(Profile.objects.exists() or Pet.objects.exists() or PetPhoto.objects.exists())
        self.assertFalse(path.exists())

    def test_pages_without_profile_redirect_to_create(self):
        self.profile.delete()
        for name in ('dashboard', 'profile details', 'edit profile', 'delete profile', 'create pet',
                     'create pet photo'):
            with self.subTest(name):
                self.assertRedirects(self.client.post(reverse(name)), reverse('create profile'))


class MissingObjectTests(PetstagramTestCase):
    def test_missing_objects_return_404(self):
        for name in ('pet photo details', 'edit pet photo', 'delete pet photo', 'edit pet', 'delete pet'):
            with self.subTest(name):
                self.assertEqual(404, self.client.get(reverse(name, args=[999])).status_code)
