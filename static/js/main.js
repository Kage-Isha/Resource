/**
 * BIM Resource Share - Main JavaScript
 * Handles client-side interactions and UI enhancements
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    initTooltips();
    
    // Initialize dropdowns
    initDropdowns();
    
    // Initialize modals
    initModals();
    
    // Initialize tabs
    initTabs();
    
    // Initialize file upload preview
    initFileUploadPreview();
    
    // Initialize form validation
    initFormValidation();
    
    // Initialize location autocomplete
    initLocationAutocomplete();
    
    // Initialize material search
    initMaterialSearch();
    
    // Initialize notifications
    initNotifications();
    
    // Initialize dark mode toggle
    initDarkModeToggle();
    
    // Initialize AJAX CSRF token setup
    setupCSRFToken();
});

/**
 * Initialize tooltips using Tippy.js
 */
function initTooltips() {
    // Check if Tippy is loaded
    if (typeof tippy === 'function') {
        tippy('[data-tippy-content]', {
            animation: 'shift-away',
            delay: [100, 0],
            duration: [200, 150],
            theme: 'light-border',
            arrow: true,
            interactive: true,
        });
    }
}

/**
 * Initialize dropdown menus
 */
function initDropdowns() {
    // Close dropdowns when clicking outside
    document.addEventListener('click', function(event) {
        const dropdowns = document.querySelectorAll('.dropdown');
        dropdowns.forEach(dropdown => {
            if (!dropdown.contains(event.target)) {
                const menu = dropdown.querySelector('.dropdown-menu');
                if (menu) menu.classList.add('hidden');
            }
        });
    });
    
    // Toggle dropdown on button click
    document.querySelectorAll('.dropdown-toggle').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            const menu = this.nextElementSibling;
            if (menu && menu.classList.contains('dropdown-menu')) {
                menu.classList.toggle('hidden');
            }
        });
    });
}

/**
 * Initialize modal dialogs
 */
function initModals() {
    // Close modals when clicking the close button or outside
    document.querySelectorAll('.modal').forEach(modal => {
        const closeButton = modal.querySelector('[data-dismiss="modal"]');
        if (closeButton) {
            closeButton.addEventListener('click', () => {
                modal.classList.add('hidden');
            });
        }
        
        // Close when clicking outside the modal content
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                modal.classList.add('hidden');
            }
        });
    });
    
    // Open modals
    document.querySelectorAll('[data-toggle="modal"]').forEach(button => {
        button.addEventListener('click', function() {
            const target = this.getAttribute('data-target');
            const modal = document.querySelector(target);
            if (modal) {
                modal.classList.remove('hidden');
                // Focus on the first input in the modal
                const input = modal.querySelector('input, textarea, select');
                if (input) input.focus();
            }
        });
    });
}

/**
 * Initialize tab components
 */
function initTabs() {
    document.querySelectorAll('[data-tab]').forEach(tab => {
        tab.addEventListener('click', function(e) {
            e.preventDefault();
            const tabGroup = this.closest('.tab-group');
            const tabId = this.getAttribute('data-tab');
            
            // Update active tab
            tabGroup.querySelectorAll('.tab').forEach(t => {
                t.classList.remove('active');
            });
            this.classList.add('active');
            
            // Show corresponding tab content
            const tabContent = tabGroup.nextElementSibling;
            if (tabContent && tabContent.classList.contains('tab-content')) {
                tabContent.querySelectorAll('.tab-pane').forEach(pane => {
                    pane.classList.add('hidden');
                });
                const activePane = tabContent.querySelector(`#${tabId}`);
                if (activePane) activePane.classList.remove('hidden');
            }
        });
    });
}

/**
 * Initialize file upload preview
 */
function initFileUploadPreview() {
    document.querySelectorAll('.file-upload').forEach(upload => {
        const input = upload.querySelector('input[type="file"]');
        const preview = upload.querySelector('.file-upload-preview');
        const removeBtn = upload.querySelector('.file-upload-remove');
        
        if (input && preview) {
            input.addEventListener('change', function() {
                const file = this.files[0];
                if (file) {
                    if (file.type.startsWith('image/')) {
                        const reader = new FileReader();
                        reader.onload = function(e) {
                            preview.innerHTML = `<img src="${e.target.result}" class="max-h-40 mx-auto">`;
                            if (removeBtn) removeBtn.classList.remove('hidden');
                        };
                        reader.readAsDataURL(file);
                    } else {
                        preview.textContent = file.name;
                        if (removeBtn) removeBtn.classList.remove('hidden');
                    }
                }
            });
        }
        
        if (removeBtn) {
            removeBtn.addEventListener('click', function(e) {
                e.preventDefault();
                if (input) input.value = '';
                if (preview) preview.textContent = 'No file selected';
                this.classList.add('hidden');
            });
        }
    });
}

/**
 * Initialize form validation
 */
function initFormValidation() {
    // Add validation classes on form submission
    document.querySelectorAll('form[novalidate]').forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!this.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
                
                // Add was-validated class to show validation messages
                this.classList.add('was-validated');
                
                // Scroll to first invalid field
                const invalidField = this.querySelector(':invalid');
                if (invalidField) {
                    invalidField.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    invalidField.focus();
                }
            }
        });
    });
    
    // Real-time validation on input
    document.querySelectorAll('input, textarea, select').forEach(input => {
        input.addEventListener('input', function() {
            if (this.checkValidity()) {
                this.classList.remove('is-invalid');
                this.classList.add('is-valid');
            } else {
                this.classList.remove('is-valid');
                this.classList.add('is-invalid');
            }
        });
    });
}

/**
 * Initialize location autocomplete using Google Places API
 */
function initLocationAutocomplete() {
    const locationInput = document.getElementById('location');
    if (locationInput && typeof google !== 'undefined' && google.maps) {
        const autocomplete = new google.maps.places.Autocomplete(locationInput, {
            types: ['geocode'],
            componentRestrictions: { country: 'np' } // Default to Nepal, can be made configurable
        });
        
        autocomplete.addListener('place_changed', function() {
            const place = autocomplete.getPlace();
            if (!place.geometry) {
                return;
            }
            
            // Update hidden fields with location data
            const lat = place.geometry.location.lat();
            const lng = place.geometry.location.lng();
            
            document.getElementById('latitude').value = lat;
            document.getElementById('longitude').value = lng;
            
            // Extract address components
            let address = '';
            let city = '';
            let country = '';
            
            for (const component of place.address_components) {
                const componentType = component.types[0];
                
                switch (componentType) {
                    case 'street_number':
                        address = component.long_name;
                        break;
                    case 'route':
                        address = address ? `${address} ${component.long_name}` : component.long_name;
                        break;
                    case 'locality':
                        city = component.long_name;
                        break;
                    case 'country':
                        country = component.long_name;
                        break;
                }
            }
            
            // Update form fields
            if (document.getElementById('city')) {
                document.getElementById('city').value = city;
            }
            if (document.getElementById('country')) {
                document.getElementById('country').value = country;
            }
            if (document.getElementById('address')) {
                document.getElementById('address').value = address;
            }
        });
    }
}

/**
 * Initialize material search with debounce
 */
function initMaterialSearch() {
    const searchInput = document.getElementById('material-search');
    if (!searchInput) return;
    
    let timeoutId;
    
    searchInput.addEventListener('input', function() {
        clearTimeout(timeoutId);
        const searchTerm = this.value.trim();
        
        if (searchTerm.length < 2) {
            // Clear results if search term is too short
            updateSearchResults([]);
            return;
        }
        
        // Show loading state
        const searchContainer = this.closest('.search-container');
        if (searchContainer) {
            searchContainer.classList.add('search-loading');
        }
        
        // Debounce the search
        timeoutId = setTimeout(() => {
            fetch(`/api/materials/search?q=${encodeURIComponent(searchTerm)}`, {
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'Accept': 'application/json'
                }
            })
            .then(response => response.json())
            .then(data => {
                updateSearchResults(data.results || []);
            })
            .catch(error => {
                console.error('Search error:', error);
                updateSearchResults([]);
            })
            .finally(() => {
                if (searchContainer) {
                    searchContainer.classList.remove('search-loading');
                }
            });
        }, 300);
    });
    
    function updateSearchResults(results) {
        const resultsContainer = document.getElementById('search-results');
        if (!resultsContainer) return;
        
        if (results.length === 0) {
            resultsContainer.innerHTML = '<div class="p-4 text-gray-500">No results found</div>';
            resultsContainer.classList.remove('hidden');
            return;
        }
        
        const resultsHTML = results.map(result => `
            <a href="${result.url}" class="block p-3 hover:bg-gray-50 dark:hover:bg-gray-700 border-b border-gray-100 dark:border-gray-600">
                <div class="flex items-center">
                    <div class="flex-shrink-0">
                        <img src="${result.thumbnail || '/static/images/placeholder-book.jpg'}" alt="${result.title}" class="h-12 w-12 object-cover rounded">
                    </div>
                    <div class="ml-3">
                        <div class="font-medium text-gray-900 dark:text-white">${result.title}</div>
                        <div class="text-sm text-gray-500">${result.author || 'Unknown Author'}</div>
                        <div class="mt-1 flex items-center text-xs text-gray-400">
                            <span>${result.semester || ''}</span>
                            ${result.distance ? `<span class="mx-1">•</span><span>${result.distance} km away</span>` : ''}
                        </div>
                    </div>
                </div>
            </a>
        `).join('');
        
        resultsContainer.innerHTML = resultsHTML;
        resultsContainer.classList.remove('hidden');
    }
}

/**
 * Initialize notification system
 */
function initNotifications() {
    // Auto-dismiss notifications after 5 seconds
    const notifications = document.querySelectorAll('.alert-dismissible');
    notifications.forEach(notification => {
        setTimeout(() => {
            notification.style.opacity = '0';
            setTimeout(() => {
                notification.remove();
            }, 300);
        }, 5000);
    });
    
    // Close button for notifications
    document.querySelectorAll('[data-dismiss="alert"]').forEach(button => {
        button.addEventListener('click', function() {
            const alert = this.closest('.alert');
            if (alert) {
                alert.style.opacity = '0';
                setTimeout(() => {
                    alert.remove();
                }, 300);
            }
        });
    });
}

/**
 * Initialize dark mode toggle
 */
function initDarkModeToggle() {
    const darkModeToggle = document.getElementById('dark-mode-toggle');
    if (!darkModeToggle) return;
    
    // Check for saved user preference, if any, on load
    const savedTheme = localStorage.getItem('theme') || 
                      (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    
    // Apply the saved theme
    if (savedTheme === 'dark') {
        document.documentElement.classList.add('dark');
        darkModeToggle.checked = true;
    }
    
    // Toggle theme on button click
    darkModeToggle.addEventListener('change', function() {
        if (this.checked) {
            document.documentElement.classList.add('dark');
            localStorage.setItem('theme', 'dark');
        } else {
            document.documentElement.classList.remove('dark');
            localStorage.setItem('theme', 'light');
        }
    });
}

/**
 * Set up CSRF token for AJAX requests
 */
function setupCSRFToken() {
    const csrftoken = document.querySelector('[name=csrfmiddlewaretoken]');
    if (csrftoken) {
        // For AJAX requests with Django
        $.ajaxSetup({
            headers: { 'X-CSRFToken': csrftoken.value }
        });
        
        // For Fetch API
        const csrfToken = csrftoken.value;
        const originalFetch = window.fetch;
        window.fetch = function(resource, options = {}) {
            options.headers = {
                ...options.headers,
                'X-CSRFToken': csrfToken,
                'X-Requested-With': 'XMLHttpRequest'
            };
            return originalFetch(resource, options);
        };
    }
}

/**
 * Debounce function to limit the rate at which a function can fire
 */
function debounce(func, wait, immediate) {
    let timeout;
    return function() {
        const context = this, args = arguments;
        const later = function() {
            timeout = null;
            if (!immediate) func.apply(context, args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func.apply(context, args);
    };
}

/**
 * Throttle function to limit the rate at which a function can fire
 */
function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Export functions for use in other modules
window.BIMResourceShare = {
    debounce,
    throttle,
    initTooltips,
    initDropdowns,
    initModals,
    initTabs,
    initFileUploadPreview,
    initFormValidation,
    initLocationAutocomplete,
    initMaterialSearch,
    initNotifications,
    initDarkModeToggle,
    setupCSRFToken
};
