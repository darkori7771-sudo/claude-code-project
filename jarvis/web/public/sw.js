// Notifications only. The app itself is not cached: a stale assistant is worse than an offline message.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("push", (e) => {
  const n = e.data ? e.data.json() : { title: "TajJarvis", body: "" };
  e.waitUntil(self.registration.showNotification(n.title, { body: n.body, tag: n.tag, icon: "/icon-192.png", badge: "/icon-192.png", requireInteraction: true }));
});
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: "window" }).then((c) => (c[0] ? c[0].focus() : self.clients.openWindow("/"))));
});
