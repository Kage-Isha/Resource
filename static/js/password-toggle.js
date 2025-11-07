// Password visibility toggle functionality
// This script adds eye icons to all password fields for show/hide functionality

document.addEventListener('DOMContentLoaded', function() {
    // Find all password input fields
    const passwordInputs = document.querySelectorAll('input[type="password"]');
    
    passwordInputs.forEach(function(input) {
        // Skip if already has toggle
        if (input.parentElement.classList.contains('password-field-wrapper')) {
            return;
        }
        
        // Create wrapper div
        const wrapper = document.createElement('div');
        wrapper.className = 'password-field-wrapper relative';
        
        // Wrap the input
        input.parentNode.insertBefore(wrapper, input);
        wrapper.appendChild(input);
        
        // Add padding to input for the icon
        input.classList.add('pr-10');
        
        // Create toggle button
        const toggleButton = document.createElement('button');
        toggleButton.type = 'button';
        toggleButton.className = 'absolute inset-y-0 right-0 pr-3 flex items-center text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 transition-colors';
        toggleButton.innerHTML = '<i class="fas fa-eye" id="eye-icon-' + input.id + '"></i>';
        
        // Add click event
        toggleButton.addEventListener('click', function() {
            const icon = document.getElementById('eye-icon-' + input.id);
            
            if (input.type === 'password') {
                input.type = 'text';
                icon.classList.remove('fa-eye');
                icon.classList.add('fa-eye-slash');
            } else {
                input.type = 'password';
                icon.classList.remove('fa-eye-slash');
                icon.classList.add('fa-eye');
            }
        });
        
        wrapper.appendChild(toggleButton);
    });
});
