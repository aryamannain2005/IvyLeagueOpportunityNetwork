/**
 * IvyLeague OpportunityNetwork - Main JavaScript
 * Real-Time Ivy League Opportunity Intelligence & Student Competency Network
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize components
    initNotifications();
    initLikeButtons();
    initSaveButtons();
    initInfiniteScroll();
    initFormValidation();
});

/**
 * CSRF Token Helper
 */
function getCsrfToken() {
    const cookieValue = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrftoken='))
        ?.split('=')[1];
    return cookieValue;
}

/**
 * Fetch with CSRF
 */
async function fetchWithCsrf(url, options = {}) {
    const defaultOptions = {
        headers: {
            'X-CSRFToken': getCsrfToken(),
            'Content-Type': 'application/json',
        },
        credentials: 'same-origin',
    };
    
    const mergedOptions = {
        ...defaultOptions,
        ...options,
        headers: {
            ...defaultOptions.headers,
            ...options.headers,
        },
    };
    
    const response = await fetch(url, mergedOptions);
    return response.json();
}

/**
 * Notifications
 */
function initNotifications() {
    const notificationCount = document.getElementById('notification-count');
    const notificationsList = document.getElementById('notifications-list');
    
    if (!notificationCount || !notificationsList) return;
    
    // Fetch notifications periodically
    async function fetchNotifications() {
        try {
            const data = await fetchWithCsrf('/community/api/notifications/');
            
            if (data.unread_count > 0) {
                notificationCount.textContent = data.unread_count;
                notificationCount.style.display = 'inline';
            } else {
                notificationCount.style.display = 'none';
            }
            
            // Update notifications list
            if (data.notifications && data.notifications.length > 0) {
                notificationsList.innerHTML = data.notifications
                    .slice(0, 5)
                    .map(n => `
                        <li>
                            <a class="dropdown-item ${n.is_read ? '' : 'fw-bold'}" href="#">
                                ${n.title}
                                <small class="text-muted d-block">${formatTimeAgo(n.created_at)}</small>
                            </a>
                        </li>
                    `)
                    .join('');
            }
        } catch (error) {
            console.error('Error fetching notifications:', error);
        }
    }
    
    // Initial fetch
    fetchNotifications();
    
    // Refresh every 30 seconds
    setInterval(fetchNotifications, 30000);
}

/**
 * Like Buttons
 */
function initLikeButtons() {
    document.querySelectorAll('.like-btn').forEach(btn => {
        btn.addEventListener('click', async function(e) {
            e.preventDefault();
            
            const postId = this.dataset.postId;
            const likeCount = this.querySelector('.like-count');
            const icon = this.querySelector('i');
            
            try {
                const data = await fetchWithCsrf(`/community/api/posts/${postId}/like/`, {
                    method: 'POST',
                });
                
                if (data.status === 'success') {
                    likeCount.textContent = data.like_count;
                    
                    if (data.liked) {
                        icon.classList.remove('far');
                        icon.classList.add('fas', 'text-danger');
                    } else {
                        icon.classList.remove('fas', 'text-danger');
                        icon.classList.add('far');
                    }
                }
            } catch (error) {
                console.error('Error liking post:', error);
            }
        });
    });
}

/**
 * Save/Bookmark Buttons
 */
function initSaveButtons() {
    document.querySelectorAll('.save-btn').forEach(btn => {
        btn.addEventListener('click', async function(e) {
            e.preventDefault();
            
            const opportunityId = this.dataset.opportunityId;
            const isSaved = this.classList.contains('saved');
            const url = isSaved 
                ? `/profile/api/unsave/${opportunityId}/`
                : `/profile/api/save/${opportunityId}/`;
            
            try {
                const data = await fetchWithCsrf(url, { method: 'POST' });
                
                if (data.status === 'success') {
                    this.classList.toggle('saved');
                    const icon = this.querySelector('i');
                    
                    if (this.classList.contains('saved')) {
                        icon.classList.remove('far');
                        icon.classList.add('fas', 'text-warning');
                        showToast('Opportunity saved!');
                    } else {
                        icon.classList.remove('fas', 'text-warning');
                        icon.classList.add('far');
                        showToast('Opportunity removed from saved.');
                    }
                }
            } catch (error) {
                console.error('Error saving opportunity:', error);
            }
        });
    });
}

/**
 * Infinite Scroll
 */
function initInfiniteScroll() {
    const container = document.querySelector('[data-infinite-scroll]');
    if (!container) return;
    
    let page = 1;
    let loading = false;
    let hasMore = true;
    
    const loadMore = async () => {
        if (loading || !hasMore) return;
        
        loading = true;
        page++;
        
        const url = new URL(window.location.href);
        url.searchParams.set('page', page);
        
        try {
            const response = await fetch(url, {
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            });
            const html = await response.text();
            
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');
            const newItems = doc.querySelectorAll('[data-infinite-item]');
            
            if (newItems.length === 0) {
                hasMore = false;
            } else {
                newItems.forEach(item => {
                    item.classList.add('fade-in');
                    container.appendChild(item);
                });
            }
        } catch (error) {
            console.error('Error loading more items:', error);
        } finally {
            loading = false;
        }
    };
    
    // Intersection Observer for infinite scroll
    const sentinel = document.createElement('div');
    sentinel.className = 'infinite-scroll-sentinel';
    container.appendChild(sentinel);
    
    const observer = new IntersectionObserver((entries) => {
        if (entries[0].isIntersecting) {
            loadMore();
        }
    }, { rootMargin: '100px' });
    
    observer.observe(sentinel);
}

/**
 * Form Validation
 */
function initFormValidation() {
    document.querySelectorAll('form[data-validate]').forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
}

/**
 * Toast Notifications
 */
function showToast(message, type = 'success') {
    const toastContainer = document.getElementById('toast-container') || createToastContainer();
    
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    
    toastContainer.appendChild(toast);
    
    const bsToast = new bootstrap.Toast(toast, { autohide: true, delay: 3000 });
    bsToast.show();
    
    toast.addEventListener('hidden.bs.toast', () => toast.remove());
}

function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    document.body.appendChild(container);
    return container;
}

/**
 * Time Formatting
 */
function formatTimeAgo(dateString) {
    const date = new Date(dateString);
    const now = new Date();
    const seconds = Math.floor((now - date) / 1000);
    
    const intervals = {
        year: 31536000,
        month: 2592000,
        week: 604800,
        day: 86400,
        hour: 3600,
        minute: 60,
    };
    
    for (const [unit, secondsInUnit] of Object.entries(intervals)) {
        const interval = Math.floor(seconds / secondsInUnit);
        if (interval >= 1) {
            return `${interval} ${unit}${interval > 1 ? 's' : ''} ago`;
        }
    }
    
    return 'Just now';
}

/**
 * InCoScore Calculator
 */
async function calculateMyScore() {
    try {
        const data = await fetchWithCsrf('/ranking/api/calculate/', {
            method: 'POST',
        });
        
        if (data.status === 'success') {
            showToast(`Your InCoScore has been updated: ${data.total_score}`);
            // Refresh the page to show updated score
            setTimeout(() => window.location.reload(), 1500);
        }
    } catch (error) {
        console.error('Error calculating score:', error);
        showToast('Error calculating score. Please try again.', 'danger');
    }
}

/**
 * Chat Functions
 */
function initChat(roomId) {
    const messagesContainer = document.getElementById('chat-messages');
    const messageInput = document.getElementById('message-input');
    const sendButton = document.getElementById('send-message');
    
    if (!messagesContainer || !messageInput || !sendButton) return;
    
    // Scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    // Send message
    sendButton.addEventListener('click', async () => {
        const content = messageInput.value.trim();
        if (!content) return;
        
        try {
            const formData = new FormData();
            formData.append('content', content);
            
            const response = await fetch(`/community/api/chat/${roomId}/send/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': getCsrfToken(),
                },
                body: formData,
            });
            
            const data = await response.json();
            
            if (data.status === 'success') {
                // Add message to UI
                const messageEl = document.createElement('div');
                messageEl.className = 'chat-message sent fade-in';
                messageEl.textContent = content;
                messagesContainer.appendChild(messageEl);
                
                // Clear input and scroll
                messageInput.value = '';
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
            }
        } catch (error) {
            console.error('Error sending message:', error);
        }
    });
    
    // Send on Enter
    messageInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendButton.click();
        }
    });
}
