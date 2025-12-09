from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, get_user_model
from django.utils import timezone
from datetime import datetime, time as _time
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Q
from .models import Donor
from .models import Recipient
from .models import Inventory
from .models import BloodRequest, Donation, Appointment, Notification
from django.db.models import Count
from datetime import timedelta

# Create your views here.

def home(request):
    return HttpResponse("Welcome to the Home Page!")

def users(request):
    return HttpResponse("Welcome to the Users Page!")

def donars(request):
    return HttpResponse("Welcome to the Donars Page!")

def html(request):
    return render(request,'index.html')

def login(request):
    return render(request,'login.html')

def signup(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        blood_group = request.POST.get('blood_group', '').strip()
        role = request.POST.get('role', '').strip()
        password = request.POST.get('password', '')

        if not full_name or not email or not phone or not blood_group or not role or not password:
            messages.error(request, 'Please fill in all required fields.')
            return render(request, 'signup.html')

        User = get_user_model()
        # Prevent duplicate users by email
        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, 'An account with this email already exists. Please login.')
            return render(request, 'signup.html')

        try:
            username = email if email else phone
            user = User.objects.create_user(username=username, email=email, password=password, first_name=full_name)
            user.save()

            if role == 'donor':
                donor = Donor(donor_name=full_name, age=0, blood_group=blood_group, contact_info=phone, address='', no_of_donations=0)
                donor.save()
            else:
                # set required_date to today to satisfy non-null constraint
                today = timezone.now().date()
                recipient = Recipient(recipient_name=full_name, age=0, required_blood_group=blood_group, contact_info=phone, address='', required_date=today)
                recipient.save()

            messages.success(request, 'Account created successfully. Please login.')
            return redirect('login')
        except Exception as e:
            messages.error(request, 'Unable to create account. Please try again.')
            return render(request, 'signup.html')

    return render(request,'signup.html')

def dashboard(request):
    # Check if user is logged in
    if 'user_id' not in request.session and not request.user.is_authenticated:
        messages.warning(request, 'Please log in first.')
        return redirect('login')

    # Basic user info
    user_name = request.session.get('user_name') or (request.user.get_full_name() if hasattr(request.user, 'get_full_name') else request.user.username)
    user_role = request.session.get('user_role')

    # Aggregated stats
    total_donors = Donor.objects.count()
    total_requests = BloodRequest.objects.count()
    total_units_agg = Inventory.objects.aggregate(total=Sum('units_available'))
    total_units = total_units_agg.get('total') or 0

    # Low stock: any blood group with units less than or equal to threshold
    low_stock_threshold = 5
    low_stock_list = Inventory.objects.filter(units_available__lte=low_stock_threshold).order_by('units_available')
    low_stock = low_stock_list.exists()

    # Recent activity: combine donations, blood requests and inventory transactions
    recent_activity = []

    for d in Donation.objects.all().order_by('-date')[:10]:
        # Donation.date is a DateField; convert to timezone-aware datetime for consistent formatting/sorting
        try:
            ts = datetime.combine(d.date, _time.min)
            if timezone.is_naive(ts):
                ts = timezone.make_aware(ts)
        except Exception:
            ts = getattr(d, 'date')

        recent_activity.append({
            'type': 'Donation',
            'user': getattr(d.user, 'username', str(d.user)),
            'details': f"Donation: {d.units} unit(s) at {d.center}",
            'timestamp': ts
        })

    for r in BloodRequest.objects.all().order_by('-created_at')[:10]:
        recent_activity.append({
            'type': 'Request',
            'user': getattr(r.user, 'username', str(r.user)),
            'details': f"Request: {r.units} unit(s) of {r.blood_group}",
            'timestamp': getattr(r, 'created_at')
        })

    for i in Inventory.objects.all().order_by('-transaction_date')[:10]:
        recent_activity.append({
            'type': 'Inventory',
            'user': None,
            'details': f"Inventory {i.action_type}: {i.units_change:+d} units ({i.blood_group})",
            'timestamp': getattr(i, 'transaction_date')
        })

    # Sort combined activity by date (descending) and trim
    recent_activity = sorted(recent_activity, key=lambda x: x['timestamp'], reverse=True)[:10]

    # Urgent requests: prefer requests explicitly marked as 'urgent' in status, otherwise recent requests (last 3 days)
    urgent_requests = BloodRequest.objects.filter(status__icontains='urgent').order_by('-created_at')
    if not urgent_requests.exists():
        three_days_ago = timezone.now() - timezone.timedelta(days=3)
        urgent_requests = BloodRequest.objects.filter(created_at__gte=three_days_ago).order_by('-created_at')[:10]

    context = {
        'user_name': user_name,
        'user_role': user_role,
        'total_donors': total_donors,
        'total_requests': total_requests,
        'total_units': total_units,
        'low_stock': low_stock,
        'low_stock_list': low_stock_list,
        'recent_activity': recent_activity,
        'urgent_requests': urgent_requests,
    }

    return render(request, 'dashboard.html', context)


def verify(request):
    """Verify credentials against Django's User model using username or email.

    If valid: log the user in and redirect to `dashboard`.
    If invalid: add an error message and redirect back to `login`.
    """
    if request.method != 'POST':
        return redirect('login')

    identifier = request.POST.get('identifier', '').strip()
    password = request.POST.get('password', '').strip()

    if not identifier or not password:
        messages.error(request, 'Please provide both username/email and password.')
        return redirect('login')

    # Try authenticating by username first
    user = authenticate(request, username=identifier, password=password)

    # If not found, try to find by email and authenticate using that user's username
    if user is None:
        User = get_user_model()
        try:
            found = User.objects.filter(email__iexact=identifier).first()
            if found:
                user = authenticate(request, username=found.get_username(), password=password)
        except Exception:
            user = None

    if user is not None:
        auth_login(request, user)
        messages.success(request, f'Welcome back, {user.get_full_name() or user.get_username()}!')
        return redirect('dashboard')

    messages.error(request, 'Invalid username or password.')
    return redirect('login')

def add_donor(request):
    if request.method == "POST":
        donor_name = request.POST.get("donor_name")
        age = request.POST.get("age")
        blood_group = request.POST.get("blood_group")       
        contact_info = request.POST.get("contact_info")
        address = request.POST.get("address")  
        last_donation_date = request.POST.get("last_donation_date")
        no_of_donations = request.POST.get("no_of_donations")
        new_donor = Donor(
            donor_name=donor_name,
            age=age,
            blood_group=blood_group,
            contact_info=contact_info,
            address=address,
            last_donation_date=last_donation_date,
            no_of_donations=no_of_donations,
        )
        new_donor.save()
        return HttpResponse("Donor added successfully!")
    else:
        return HttpResponse("Invalid request method.")
def add1(request):
    return render(request, 'donor.html')


def list_donors(request):
    """Display all donors in a table."""
    donors = Donor.objects.all().order_by('-id')

    # Most common blood group
    most_common_group = (
        Donor.objects.values("blood_group")
        .annotate(count=Count("blood_group"))
        .order_by("-count")
    )
    most_common = most_common_group[0]["blood_group"] if most_common_group else "N/A"

    # Count of rare groups (O-)
    rare_groups = donors.filter(blood_group__in=["O-"]).count()

    context = {
        "donors": donors,
        "most_common": most_common,
        "rare_groups": rare_groups,
    }

    return render(request, 'listofdonors.html', context)


def add_recipient(request):
    if request.method == "POST":
        recipient_name = request.POST.get("recipient_name")
        age = request.POST.get("age")    
        required_blood_group = request.POST.get("required_blood_group")  
        contact_info = request.POST.get("contact_info")
        address = request.POST.get("address")  
        required_date = request.POST.get("required_date")
        new_recipient = Recipient(
            recipient_name=recipient_name,
            age=age,
            required_blood_group=required_blood_group,
            contact_info=contact_info,
            address=address,
            required_date=required_date,
        )
        new_recipient.save()
        return HttpResponse("Recipient added successfully!")
    else:
        return HttpResponse("Invalid request method.")
def add2(request):
    return render(request, 'recipient.html')

def list_recipients(request):
    """Display all recipients in a table."""
    recipients = Recipient.objects.all().order_by('-id')
    
     # Urgent Requests: requests whose required_date is today or earlier
    today = timezone.now().date()
    urgent_requests = recipients.filter(required_date__lte=today).count()

    # Most Requested Blood Group
    most_requested_group_data = (
        recipients.values('required_blood_group')
        .annotate(count=Count('required_blood_group'))
        .order_by('-count')
    )
    most_requested_group = most_requested_group_data[0]['required_blood_group'] if most_requested_group_data else 'N/A'

    context = {
        'recipients': recipients,
        'urgent_requests': urgent_requests,
        'most_requested_group': most_requested_group,
    }
    return render(request, 'listofrequests.html', context)

def add_inventory(request):
    if request.method == "POST":
        blood_group = request.POST.get("blood_group")
        units_available = request.POST.get("units_available")  
        expiry_date = request.POST.get("expiry_date") 
        units_change = request.POST.get("units_change")
        action_type = request.POST.get("action_type")
        transaction_date = request.POST.get("transaction_date")
        new_inventory = Inventory(
            blood_group=blood_group,
            units_available=units_available,
            expiry_date=expiry_date,
            units_change=units_change,
            action_type=action_type,
            transaction_date=transaction_date,
        )
        new_inventory.save()
        return HttpResponse("Inventory added successfully!")
    else:
        return HttpResponse("Invalid request method.")

def bloodstock(request):
    """Render the blood stock page with all inventory records."""
    # Optionally protect the view to logged-in users if required
    inventory_list = Inventory.objects.all().order_by('blood_group')

    
    # Blood Types card: total blood groups
    blood_types_count = inventory_list.count()

    # Low Stock: units_available <= 5
    low_stock = inventory_list.filter(units_available__lte=5).count()

    # Expiring Soon: expiry_date within next 30 days
    
    today = timezone.now().date()
    expiring_soon = inventory_list.filter(
        expiry_date__lte=today + timedelta(days=30)
    ).count()


    context = {
        'inventory_list': inventory_list,
        'blood_types_count': blood_types_count,
        'low_stock': low_stock,
        'expiring_soon': expiring_soon,
    }

    return render(request, 'bloodstock.html', context)
def add3(request):
    return render(request, 'inventory.html')


def history(request):
    # Require login to view personal history
    if not request.user.is_authenticated:
        messages.warning(request, 'Please log in to view your history.')
        return redirect('login')

    user = request.user

    # Donation history: pull from Donation model filtered by logged-in user
    donations_qs = Donation.objects.filter(user=user).select_related('user').order_by('-date')

    # Request history: pull from Recipient model (all recipients, no user filtering)
    requests_qs = Recipient.objects.all().order_by('-id')

    # Appointments and notifications filtered by user
    appointments_qs = Appointment.objects.filter(user=user).select_related('user').order_by('-date')
    notifications_qs = Notification.objects.filter(user=user).select_related('user').order_by('is_read', '-created_at')

    context = {
        "requests": requests_qs,
        "donations": donations_qs,
        "appointments": appointments_qs,
        "notifications": notifications_qs,
        # extras for totals
        "total_requests": requests_qs.count(),
        "total_donations": donations_qs.count(),
        "total_appointments": appointments_qs.count(),
        "unread_notifications": notifications_qs.filter(is_read=False).count(),
    }

    return render(request, "history.html", context)



# def donor_list(request):

#     donors = Donor.objects.all()
    
    # Blood group counts
    # a_positive = donors.filter(blood_group="A+")
    # a_negative = donors.filter(blood_group="A-")
    # b_positive = donors.filter(blood_group="B+")
    # b_negative = donors.filter(blood_group="B-")
    # o_positive = donors.filter(blood_group="O+")
    # o_negative = donors.filter(blood_group="O-")
    # ab_positive = donors.filter(blood_group="AB+")
    # ab_negative = donors.filter(blood_group="AB-")
    # # print(a_positive)

    # return render(request, "listofdonors.html", {
    #     "donors": donors,
    #     "a_positive": a_positive,
    #     "a_negative": a_negative,
    #     "b_positive": b_positive,
    #     "b_negative": b_negative,
    #     "o_positive": o_positive,
    #     "o_negative": o_negative,
    #     "ab_positive": ab_positive,
    #     "ab_negative": ab_negative,
    # })

# # donors = Donor.objects.all()


# def donor_list(request):

#     donors = Donor.objects.all()
# # 1️ Total donors
#     total_donors = donors.count()



#     return render(request, "listofdonors.html", context)
