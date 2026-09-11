// Shopea Interactive JavaScript
document.addEventListener('DOMContentLoaded', () => {
    // 1. Flash Sale Countdown Ticker
    const hoursEl = document.getElementById('flash-hours');
    const minsEl = document.getElementById('flash-mins');
    const secsEl = document.getElementById('flash-secs');

    if (hoursEl && minsEl && secsEl) {
        let totalSeconds = 2 * 3600 + 45 * 60 + 18; // 2h 45m 18s initial

        setInterval(() => {
            if (totalSeconds > 0) {
                totalSeconds--;
            } else {
                totalSeconds = 3 * 3600; // Reset
            }

            const h = Math.floor(totalSeconds / 3600);
            const m = Math.floor((totalSeconds % 3600) / 60);
            const s = totalSeconds % 60;

            hoursEl.textContent = String(h).padStart(2, '0');
            minsEl.textContent = String(m).padStart(2, '0');
            secsEl.textContent = String(s).padStart(2, '0');
        }, 1000);
    }

    // 2. Product Detail Quantity Controls
    const qtyInput = document.getElementById('quantity');
    const btnMinus = document.getElementById('btn-qty-minus');
    const btnPlus = document.getElementById('btn-qty-plus');

    if (qtyInput && btnMinus && btnPlus) {
        const maxStock = parseInt(qtyInput.getAttribute('max')) || 999;

        btnMinus.addEventListener('click', () => {
            let currentVal = parseInt(qtyInput.value) || 1;
            if (currentVal > 1) {
                qtyInput.value = currentVal - 1;
            }
        });

        btnPlus.addEventListener('click', () => {
            let currentVal = parseInt(qtyInput.value) || 1;
            if (currentVal < maxStock) {
                qtyInput.value = currentVal + 1;
            }
        });
    }

    // 3. Product Thumbnail Selector
    const mainImg = document.querySelector('.detail-main-img');
    const thumbImgs = document.querySelectorAll('.detail-thumbs .thumb-img');

    if (mainImg && thumbImgs.length > 0) {
        thumbImgs.forEach((thumb) => {
            thumb.style.cursor = 'pointer';
            thumb.addEventListener('click', () => {
                mainImg.src = thumb.src;
                thumbImgs.forEach(t => t.style.opacity = '0.6');
                thumb.style.opacity = '1';
            });
        });
    }
});
