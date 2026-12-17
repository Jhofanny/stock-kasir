document.addEventListener('DOMContentLoaded', function () {
  // 1. Konfirmasi hapus
  document.querySelectorAll('form[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      var msg = form.getAttribute('data-confirm') || 'Yakin?';
      if (!window.confirm(msg)) {
        e.preventDefault();
        e.stopImmediatePropagation();
        return false;
      }
    });
  });

  // 3. Flash message auto-hide (keluar memudar + naik; animasi masuk
  //    CSS dimatikan dulu agar tidak menimpa transisi keluar)
  document.querySelectorAll('.flash').forEach(function (el) {
    setTimeout(function () {
      el.style.animation = 'none';
      void el.offsetWidth;
      el.classList.add('flash-out');
      setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 500);
    }, 5000);
  });

  // 2. POS
  var posApp = document.getElementById('pos-app');
  if (!posApp) return;

  var cart = {};
  var discountInput = document.getElementById('discount');
  var paidInput = document.getElementById('paid');
  var errorEl = document.getElementById('pos-error');
  var cartBody = document.getElementById('cart-body') || document.querySelector('[data-cart-body]');
  var subtotalEl = document.getElementById('subtotal');
  var totalEl = document.getElementById('total');
  var changeEl = document.getElementById('change');
  var checkoutBtn = document.getElementById('btn-checkout');
  var successEl = document.getElementById('pos-success');

  function rupiah(n) {
    n = Math.round(Number(n) || 0);
    var neg = n < 0;
    var s = Math.abs(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.');
    return (neg ? '-' : '') + 'Rp ' + s;
  }

  function getSubtotal() {
    var sub = 0;
    for (var k in cart) {
      if (Object.prototype.hasOwnProperty.call(cart, k)) {
        sub += cart[k].price * cart[k].qty;
      }
    }
    return sub;
  }

  function getDiscount() {
    var v = parseInt(String(discountInput ? discountInput.value : '0').replace(/[^\d-]/g, ''), 10);
    return isNaN(v) ? 0 : Math.max(0, v);
  }

  function getTotal() {
    var t = getSubtotal() - getDiscount();
    return t < 0 ? 0 : t;
  }

  function getPaid() {
    var v = parseInt(String(paidInput ? paidInput.value : '0').replace(/[^\d-]/g, ''), 10);
    return isNaN(v) ? 0 : v;
  }

  // Umpan balik animasi (transform/opacity saja, tidak menahan klik).
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function pulse(el) {
    if (!el || reduceMotion) return;
    el.classList.remove('pulse');
    void el.offsetWidth;
    el.classList.add('pulse');
  }
  var lastTotalText = totalEl ? totalEl.textContent : null;
  var lastChangeText = changeEl ? changeEl.textContent : null;

  function renderCart(flashId) {
    if (!cartBody) return;
    cartBody.innerHTML = '';
    var keys = Object.keys(cart);
    if (keys.length === 0) {
      var tr = document.createElement('tr');
      var td = document.createElement('td');
      td.colSpan = 5;
      td.textContent = 'Keranjang kosong';
      td.style.textAlign = 'center';
      tr.appendChild(td);
      cartBody.appendChild(tr);
    }
    keys.forEach(function (id) {
      var item = cart[id];
      var tr = document.createElement('tr');
      tr.setAttribute('data-row-id', id);

      var tdName = document.createElement('td');
      tdName.textContent = item.name;

      var tdPrice = document.createElement('td');
      tdPrice.textContent = rupiah(item.price);

      var tdQty = document.createElement('td');
      tdQty.className = 'qty-cell';
      tdQty.style.whiteSpace = 'nowrap';

      var btnMinus = document.createElement('button');
      btnMinus.type = 'button';
      btnMinus.textContent = '-';
      btnMinus.setAttribute('data-action', 'minus');
      btnMinus.setAttribute('data-id', id);

      var qtySpan = document.createElement('span');
      qtySpan.textContent = item.qty;
      qtySpan.style.margin = '0 8px';
      if (flashId != null && String(flashId) === String(id) && !reduceMotion) {
        tr.classList.add('row-flash');
        qtySpan.classList.add('qty-pop');
      }

      var btnPlus = document.createElement('button');
      btnPlus.type = 'button';
      btnPlus.textContent = '+';
      btnPlus.setAttribute('data-action', 'plus');
      btnPlus.setAttribute('data-id', id);

      tdQty.appendChild(btnMinus);
      tdQty.appendChild(qtySpan);
      tdQty.appendChild(btnPlus);

      var tdLine = document.createElement('td');
      tdLine.textContent = rupiah(item.price * item.qty);

      var tdDel = document.createElement('td');
      var btnDel = document.createElement('button');
      btnDel.type = 'button';
      btnDel.textContent = 'Hapus';
      btnDel.setAttribute('data-action', 'remove');
      btnDel.setAttribute('data-id', id);
      tdDel.appendChild(btnDel);

      tr.appendChild(tdName);
      tr.appendChild(tdPrice);
      tr.appendChild(tdQty);
      tr.appendChild(tdLine);
      tr.appendChild(tdDel);
      cartBody.appendChild(tr);
    });

    if (subtotalEl) subtotalEl.textContent = rupiah(getSubtotal());
    if (totalEl) {
      totalEl.textContent = rupiah(getTotal());
      if (flashId != null && totalEl.textContent !== lastTotalText) pulse(totalEl);
      lastTotalText = totalEl.textContent;
    }
    updateChange();
  }

  function updateChange() {
    if (!changeEl) return;
    var total = getTotal();
    var paid = getPaid();
    // Sebelum bayar diisi, tampilkan Rp 0 (bukan kembalian negatif).
    changeEl.textContent = rupiah(paid === 0 ? 0 : paid - total);
  }

  function addToCart(id, name, price) {
    if (cart[id]) {
      cart[id].qty += 1;
    } else {
      cart[id] = { id: id, name: name, price: price, qty: 1 };
    }
    renderCart(id);
  }

  // Event delegation untuk produk
  posApp.addEventListener('click', function (e) {
    var card = e.target.closest('[data-id][data-price][data-name]');
    if (card && posApp.contains(card)) {
      var id = parseInt(card.getAttribute('data-id'), 10);
      var name = card.getAttribute('data-name');
      var price = parseInt(card.getAttribute('data-price'), 10) || 0;
      addToCart(id, name, price);
      if (!reduceMotion) {
        card.classList.remove('just-added');
        void card.offsetWidth;
        card.classList.add('just-added');
      }
      return;
    }

    var btn = e.target.closest('button[data-action]');
    if (btn && cartBody && cartBody.contains(btn)) {
      var action = btn.getAttribute('data-action');
      var pid = btn.getAttribute('data-id');
      if (!cart[pid]) return;
      if (action === 'plus') {
        cart[pid].qty += 1;
      } else if (action === 'minus') {
        cart[pid].qty -= 1;
        if (cart[pid].qty <= 0) delete cart[pid];
      } else if (action === 'remove') {
        delete cart[pid];
      }
      renderCart(pid);
    }
  });

  // Keyboard: ubin produk bisa diaktifkan dengan Enter/Spasi.
  posApp.addEventListener('keydown', function (e) {
    if ((e.key === 'Enter' || e.key === ' ') && e.target.classList && e.target.classList.contains('product-card')) {
      e.preventDefault();
      e.target.click();
    }
  });

  if (discountInput) {
    discountInput.addEventListener('input', function () {
      var raw = String(discountInput.value).replace(/[^\d]/g, '');
      var v = parseInt(raw || '0', 10);
      discountInput.value = raw === '' ? '' : String(v);
      var total = getTotal();
      if (totalEl) {
        totalEl.textContent = rupiah(total);
        if (totalEl.textContent !== lastTotalText) pulse(totalEl);
        lastTotalText = totalEl.textContent;
      }
      updateChange();
    });
  }

  if (paidInput) {
    paidInput.addEventListener('input', function () {
      var raw = String(paidInput.value).replace(/[^\d]/g, '');
      var v = parseInt(raw || '0', 10);
      paidInput.value = raw === '' ? '' : String(v);
      updateChange();
      if (changeEl && changeEl.textContent !== lastChangeText) pulse(changeEl);
      if (changeEl) lastChangeText = changeEl.textContent;
    });
  }

  if (checkoutBtn) {
    checkoutBtn.addEventListener('click', function () {
      if (errorEl) { errorEl.textContent = ''; errorEl.style.display = 'none'; }
      var items = Object.keys(cart).map(function (k) {
        return { product_id: cart[k].id, qty: cart[k].qty };
      });
      if (items.length === 0) {
        if (errorEl) { errorEl.textContent = 'Keranjang masih kosong.'; errorEl.style.display = ''; }
        return;
      }
      var payload = {
        items: items,
        discount: getDiscount(),
        paid: getPaid()
      };
      checkoutBtn.disabled = true;
      fetch('/kasir/checkout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify(payload)
      })
        .then(function (res) {
          return res.json().then(function (data) { return { ok: res.ok, data: data }; });
        })
        .then(function (result) {
          var data = result.data || {};
          if (result.ok && data.ok) {
            var saleId = data.sale_id || (data.sale && data.sale.id);
            var total = data.total != null ? data.total : getTotal();
            var paid = data.paid != null ? data.paid : getPaid();
            var change = data.change != null ? data.change : (paid - total);
            var invoice = data.invoice || data.invoice_no || ('#' + saleId);
            if (successEl) {
              successEl.innerHTML = '';
              successEl.style.display = '';
              var h = document.createElement('h3');
              h.textContent = 'Transaksi Berhasil';
              var p1 = document.createElement('p');
              p1.textContent = 'Invoice: ' + invoice;
              var p2 = document.createElement('p');
              p2.textContent = 'Total: ' + rupiah(total);
              var p3 = document.createElement('p');
              p3.textContent = 'Kembalian: ' + rupiah(change);
              var a = document.createElement('a');
              a.href = '/kasir/struk/' + saleId;
              a.textContent = 'Lihat Struk';
              successEl.appendChild(h);
              successEl.appendChild(p1);
              successEl.appendChild(p2);
              successEl.appendChild(p3);
              successEl.appendChild(a);
            }
            cart = {};
            if (discountInput) discountInput.value = '';
            if (paidInput) paidInput.value = '';
            renderCart();
          } else {
            var msg = (data && (data.message || data.error)) || 'Terjadi kesalahan saat checkout.';
            if (errorEl) { errorEl.textContent = msg; errorEl.style.display = ''; }
          }
        })
        .catch(function () {
          if (errorEl) { errorEl.textContent = 'Gagal terhubung ke server.'; errorEl.style.display = ''; }
        })
        .then(function () {
          checkoutBtn.disabled = false;
        });
    });
  }

  // Tombol cetak struk (tambahan integrator: prompt JS tidak menyebutkannya).
  var btnPrint = document.getElementById('btn-print');
  if (btnPrint) btnPrint.addEventListener('click', function () { window.print(); });

  renderCart();
});
