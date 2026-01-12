"""
Django admin configuration for the Ride Management API models.

Enhanced admin interface with:
- Better list displays with computed fields
- Inline editing for related models
- Custom actions for bulk operations
- Improved filtering and search
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.db.models import Count
from .models import User, Ride, RideEvent, APIToken


# Customize admin site header
admin.site.site_header = "Ride Management System"
admin.site.site_title = "Ride Admin"
admin.site.index_title = "Welcome to Ride Management Administration"


class RideInline(admin.TabularInline):
    """Inline display for rides associated with a user."""
    model = Ride
    fk_name = 'id_rider'
    extra = 0
    max_num = 5
    readonly_fields = ['id_ride', 'status', 'id_driver', 'pickup_time']
    fields = ['id_ride', 'status', 'id_driver', 'pickup_time']
    verbose_name = "Ride as Rider"
    verbose_name_plural = "Rides as Rider"
    can_delete = False
    show_change_link = True


class DriverRideInline(admin.TabularInline):
    """Inline display for rides where user is driver."""
    model = Ride
    fk_name = 'id_driver'
    extra = 0
    max_num = 5
    readonly_fields = ['id_ride', 'status', 'id_rider', 'pickup_time']
    fields = ['id_ride', 'status', 'id_rider', 'pickup_time']
    verbose_name = "Ride as Driver"
    verbose_name_plural = "Rides as Driver"
    can_delete = False
    show_change_link = True


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Enhanced admin configuration for User model."""
    
    list_display = [
        'email', 'full_name', 'role_badge', 'phone_number', 
        'rides_count', 'is_active', 'has_token'
    ]
    list_filter = ['role', 'is_active', 'is_staff', 'date_joined']
    search_fields = ['email', 'first_name', 'last_name', 'phone_number']
    ordering = ['-date_joined']
    list_editable = ['is_active']
    list_per_page = 25
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {
            'fields': ('first_name', 'last_name', 'phone_number'),
            'classes': ('wide',)
        }),
        ('Role & Permissions', {
            'fields': ('role', 'is_active', 'is_staff', 'is_superuser'),
            'description': 'Set user role: admin (full access), driver, or rider'
        }),
        ('Important dates', {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',)
        }),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'phone_number', 'role', 'password1', 'password2'),
        }),
    )
    
    inlines = [RideInline, DriverRideInline]
    actions = ['make_admin', 'make_driver', 'make_rider', 'activate_users', 'deactivate_users']
    
    def full_name(self, obj):
        """Display full name."""
        return f"{obj.first_name} {obj.last_name}"
    full_name.short_description = 'Name'
    full_name.admin_order_field = 'first_name'
    
    def role_badge(self, obj):
        """Display role with color badge."""
        colors = {
            'admin': '#dc3545',    # Red
            'driver': '#28a745',   # Green
            'rider': '#007bff',    # Blue
        }
        color = colors.get(obj.role, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 10px; '
            'border-radius: 3px; font-size: 11px; font-weight: bold;">{}</span>',
            color, obj.role.upper()
        )
    role_badge.short_description = 'Role'
    role_badge.admin_order_field = 'role'
    
    def rides_count(self, obj):
        """Display count of rides as rider."""
        count = Ride.objects.filter(id_rider=obj).count()
        if count > 0:
            url = reverse('admin:rides_ride_changelist') + f'?id_rider__id_user__exact={obj.id_user}'
            return format_html('<a href="{}">{} rides</a>', url, count)
        return '0 rides'
    rides_count.short_description = 'Rides'
    
    def has_token(self, obj):
        """Check if user has an API token."""
        has = hasattr(obj, 'api_token')
        if has:
            return format_html('<span style="color: green;">✓</span>')
        return format_html('<span style="color: red;">✗</span>')
    has_token.short_description = 'Token'
    
    @admin.action(description='Set role to Admin')
    def make_admin(self, request, queryset):
        updated = queryset.update(role='admin')
        self.message_user(request, f'{updated} user(s) set to admin role.')
    
    @admin.action(description='Set role to Driver')
    def make_driver(self, request, queryset):
        updated = queryset.update(role='driver')
        self.message_user(request, f'{updated} user(s) set to driver role.')
    
    @admin.action(description='Set role to Rider')
    def make_rider(self, request, queryset):
        updated = queryset.update(role='rider')
        self.message_user(request, f'{updated} user(s) set to rider role.')
    
    @admin.action(description='Activate selected users')
    def activate_users(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} user(s) activated.')
    
    @admin.action(description='Deactivate selected users')
    def deactivate_users(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} user(s) deactivated.')


class RideEventInline(admin.TabularInline):
    """Inline display for ride events."""
    model = RideEvent
    extra = 1
    readonly_fields = ['created_at']
    fields = ['description', 'created_at']
    ordering = ['-created_at']


@admin.register(Ride)
class RideAdmin(admin.ModelAdmin):
    """Enhanced admin configuration for Ride model."""
    
    list_display = [
        'id_ride', 'status_badge', 'rider_link', 'driver_link', 
        'pickup_location', 'dropoff_location', 'pickup_time', 'events_count'
    ]
    list_filter = ['status', 'pickup_time', 'id_driver']
    search_fields = [
        'id_rider__email', 'id_rider__first_name', 'id_rider__last_name',
        'id_driver__email', 'id_driver__first_name', 'id_driver__last_name'
    ]
    autocomplete_fields = ['id_rider', 'id_driver']
    date_hierarchy = 'pickup_time'
    list_per_page = 25
    
    fieldsets = (
        ('Ride Information', {
            'fields': ('status', 'pickup_time')
        }),
        ('Users', {
            'fields': ('id_rider', 'id_driver'),
            'description': 'Assign rider and driver for this ride'
        }),
        ('Pickup Location', {
            'fields': (('pickup_latitude', 'pickup_longitude'),),
            'classes': ('wide',)
        }),
        ('Dropoff Location', {
            'fields': (('dropoff_latitude', 'dropoff_longitude'),),
            'classes': ('wide',)
        }),
    )
    
    inlines = [RideEventInline]
    actions = ['set_enroute', 'set_pickup', 'set_dropoff']
    
    def status_badge(self, obj):
        """Display status with color badge."""
        colors = {
            'en-route': '#ffc107',   # Yellow
            'pickup': '#17a2b8',     # Cyan
            'dropoff': '#28a745',    # Green
        }
        color = colors.get(obj.status, '#6c757d')
        text_color = 'black' if obj.status == 'en-route' else 'white'
        return format_html(
            '<span style="background-color: {}; color: {}; padding: 3px 10px; '
            'border-radius: 3px; font-size: 11px; font-weight: bold;">{}</span>',
            color, text_color, obj.status.upper()
        )
    status_badge.short_description = 'Status'
    status_badge.admin_order_field = 'status'
    
    def rider_link(self, obj):
        """Link to rider's detail page."""
        url = reverse('admin:rides_user_change', args=[obj.id_rider.id_user])
        return format_html('<a href="{}">{}</a>', url, obj.id_rider)
    rider_link.short_description = 'Rider'
    rider_link.admin_order_field = 'id_rider__first_name'
    
    def driver_link(self, obj):
        """Link to driver's detail page."""
        url = reverse('admin:rides_user_change', args=[obj.id_driver.id_user])
        return format_html('<a href="{}">{}</a>', url, obj.id_driver)
    driver_link.short_description = 'Driver'
    driver_link.admin_order_field = 'id_driver__first_name'
    
    def pickup_location(self, obj):
        """Display pickup coordinates with map link."""
        return format_html(
            '<a href="https://www.google.com/maps?q={},{}" target="_blank" '
            'title="View on Google Maps">📍 {:.4f}, {:.4f}</a>',
            obj.pickup_latitude, obj.pickup_longitude,
            obj.pickup_latitude, obj.pickup_longitude
        )
    pickup_location.short_description = 'Pickup'
    
    def dropoff_location(self, obj):
        """Display dropoff coordinates with map link."""
        return format_html(
            '<a href="https://www.google.com/maps?q={},{}" target="_blank" '
            'title="View on Google Maps">📍 {:.4f}, {:.4f}</a>',
            obj.dropoff_latitude, obj.dropoff_longitude,
            obj.dropoff_latitude, obj.dropoff_longitude
        )
    dropoff_location.short_description = 'Dropoff'
    
    def events_count(self, obj):
        """Display count of ride events."""
        count = obj.ride_events.count()
        if count > 0:
            url = reverse('admin:rides_rideevent_changelist') + f'?id_ride__id_ride__exact={obj.id_ride}'
            return format_html('<a href="{}">{} events</a>', url, count)
        return '0 events'
    events_count.short_description = 'Events'
    
    @admin.action(description='Set status to En-Route')
    def set_enroute(self, request, queryset):
        updated = queryset.update(status='en-route')
        self.message_user(request, f'{updated} ride(s) set to en-route.')
    
    @admin.action(description='Set status to Pickup')
    def set_pickup(self, request, queryset):
        updated = queryset.update(status='pickup')
        self.message_user(request, f'{updated} ride(s) set to pickup.')
    
    @admin.action(description='Set status to Dropoff')
    def set_dropoff(self, request, queryset):
        updated = queryset.update(status='dropoff')
        self.message_user(request, f'{updated} ride(s) set to dropoff.')


@admin.register(RideEvent)
class RideEventAdmin(admin.ModelAdmin):
    """Enhanced admin configuration for RideEvent model."""
    
    list_display = ['id_ride_event', 'ride_link', 'description', 'created_at']
    list_filter = ['created_at', 'description']
    search_fields = ['description', 'id_ride__id_ride']
    autocomplete_fields = ['id_ride']
    date_hierarchy = 'created_at'
    list_per_page = 50
    ordering = ['-created_at']
    
    def ride_link(self, obj):
        """Link to ride's detail page."""
        url = reverse('admin:rides_ride_change', args=[obj.id_ride.id_ride])
        return format_html('<a href="{}">Ride #{}</a>', url, obj.id_ride.id_ride)
    ride_link.short_description = 'Ride'
    ride_link.admin_order_field = 'id_ride'


@admin.register(APIToken)
class APITokenAdmin(admin.ModelAdmin):
    """Enhanced admin configuration for APIToken model."""
    
    list_display = ['token_preview', 'user_link', 'user_role', 'created_at']
    search_fields = ['user__email', 'key']
    autocomplete_fields = ['user']
    readonly_fields = ['key', 'created_at']
    list_per_page = 25
    
    fieldsets = (
        ('Token Information', {
            'fields': ('key', 'created_at'),
            'description': 'Token is auto-generated and cannot be modified'
        }),
        ('User', {
            'fields': ('user',),
        }),
    )
    
    def token_preview(self, obj):
        """Show truncated token for security."""
        return format_html(
            '<code style="background: #f4f4f4; padding: 2px 6px; border-radius: 3px;">'
            '{}...{}</code>',
            obj.key[:8], obj.key[-8:]
        )
    token_preview.short_description = 'Token'
    
    def user_link(self, obj):
        """Link to user's detail page."""
        url = reverse('admin:rides_user_change', args=[obj.user.id_user])
        return format_html('<a href="{}">{}</a>', url, obj.user.email)
    user_link.short_description = 'User'
    user_link.admin_order_field = 'user__email'
    
    def user_role(self, obj):
        """Display user's role."""
        return obj.user.role
    user_role.short_description = 'Role'
    user_role.admin_order_field = 'user__role'
