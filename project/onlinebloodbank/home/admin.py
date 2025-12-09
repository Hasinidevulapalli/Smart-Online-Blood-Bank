from django.contrib import admin

from .models import Donor
admin.site.register(Donor)

from .models import Recipient
admin.site.register(Recipient)

from .models import Inventory
admin.site.register(Inventory)

from .models import bloodbankuser
admin.site.register(bloodbankuser)




