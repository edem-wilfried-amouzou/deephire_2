(function () {
    console.log('single_page.js loaded');
    const nav = document.getElementById('sidebar-nav');
    const pageContent = document.getElementById('page-content');
    const pageTitle = document.getElementById('page-title');
 
    function setActiveLink(page) {
        document.querySelectorAll('.nav-link').forEach(link => {
            if (link.dataset.page === page) {
                link.classList.add('bg-blue-600', 'text-white');
            } else {
                link.classList.remove('bg-blue-600', 'text-white');
            }
        });
    }
 
    async function loadPage(page, updateHistory = true) {
        try {
            const url = `${window.location.pathname}?page=${encodeURIComponent(page)}`;
            const response = await fetch(url, {
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            });
            if (!response.ok) throw new Error('Erreur ' + response.status);
            
            if (response.redirected) {
            window.location.href = response.url;
            return;
            }

            const html = await response.text();
            pageContent.innerHTML = html;
            pageTitle.textContent = page;
            
            setActiveLink(page);
 
            if (updateHistory) {
                window.history.pushState({ page }, '', url);
            }
        } catch (err) {
            pageContent.innerHTML = `<p class="text-red-600">Impossible de charger cette page.</p>`;
            console.error(err);
        }
    }
 
    nav.addEventListener('click', (e) => {
        const link = e.target.closest('.nav-link');
        if (!link) return;
        e.preventDefault();
        if (link.dataset.page === '{{ current_page }}') return;
        loadPage(link.dataset.page);
    });
 
    window.addEventListener('popstate', (e) => {
        const page = e.state?.page || 'dashboard';
        loadPage(page, false);
    });
})();
