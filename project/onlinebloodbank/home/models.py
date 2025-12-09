from django.db import models
from django.contrib.auth.models import User
    
class Donor(models.Model):
    donor_name = models.CharField(max_length=100)
    age = models.IntegerField()
    blood_group = models.CharField(max_length=10)
    contact_info = models.CharField(max_length=15)
    address = models.TextField()
    last_donation_date = models.DateField(null=True, blank=True)
    no_of_donations = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.donor_name} - {self.blood_group}"
    
class Recipient(models.Model):
    recipient_name = models.CharField(max_length=100)
    age = models.IntegerField()
    required_blood_group = models.CharField(max_length=10)
    contact_info = models.CharField(max_length=15)
    address = models.TextField()
    required_date = models.DateField()

    def __str__(self):
        return f"{self.recipient_name} - {self.required_blood_group}"
    
class Inventory(models.Model):
    blood_group = models.CharField(max_length=10)
    units_available = models.IntegerField(default=0)
    expiry_date = models.DateField()
    units_change = models.IntegerField(default=0)  # + for add, - for remove
    action_type = models.CharField(max_length=10, choices=[('add','Add'),('remove','Remove')], blank=True)
    transaction_date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.blood_group} - {self.units_available} units"
    
    class Meta:
        verbose_name_plural = "Inventory"

class bloodbankuser(models.Model):
    username = models.CharField(max_length=50, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=100)

    def __str__(self):
        return self.username
    

class BloodRequest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    blood_group = models.CharField(max_length=5)
    units = models.IntegerField()
    status = models.CharField(max_length=20, default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.blood_group}"


class Donation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    center = models.CharField(max_length=200)
    units = models.IntegerField(default=1)
    status = models.CharField(max_length=20, default="Completed")
    date = models.DateField()

    def __str__(self):
        return f"{self.user.username} - Donation"


class Appointment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    center = models.CharField(max_length=200)
    date = models.DateField()
    time = models.TimeField()
    status = models.CharField(max_length=20, default="Upcoming")

    def __str__(self):
        return f"{self.user.username} - Appointment"


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notif for {self.user.username}"


