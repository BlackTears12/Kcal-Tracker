// Chat panel behaviour that must not wait for the server: opening, closing, and keeping the
// panel inside the visible part of the screen while the mobile keyboard is open.
(function () {
  var root = document.documentElement;

  // On phones the keyboard shrinks the visual viewport but not the layout viewport, so a
  // 100dvh panel would end up partly behind the keyboard. Size the panel to what is visible.
  function syncViewport() {
    var vv = window.visualViewport;
    if (!vv) return;
    root.style.setProperty("--kcal-vvh", vv.height + "px");
    root.style.setProperty("--kcal-vv-top", vv.offsetTop + "px");
  }
  if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", syncViewport);
    window.visualViewport.addEventListener("scroll", syncViewport);
  }
  syncViewport();

  function scrollToLatest() {
    var feed = document.querySelector("#kcal-chat .kcal-chat-messages");
    if (feed) feed.scrollTop = feed.scrollHeight;
  }

  window.kcalChat = {
    open: function () {
      syncViewport();
      root.classList.add("kcal-chat-open");
      requestAnimationFrame(scrollToLatest);
    },
    close: function () {
      // Drop the keyboard together with the panel
      var active = document.activeElement;
      if (active && active.closest && active.closest("#kcal-chat")) active.blur();
      root.classList.remove("kcal-chat-open");
    },
  };

  // The form resets the message box on send, shrink it back to one line
  document.addEventListener(
    "submit",
    function (e) {
      if (!e.target || e.target.id !== "kcal-chat-form") return;
      setTimeout(function () {
        var input = document.getElementById("kcal-chat-input");
        if (input) input.style.height = "";
      }, 0);
    },
    true
  );
})();
