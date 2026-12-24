#include "printbridge_mx.h"
#include "esphome/core/hal.h"
#include "lwip/sockets.h"
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>

namespace esphome::printbridge_mx {
static constexpr const char *TAG = "printbridge_mx";
static constexpr uint8_t OUT_EP = 2;
static void drop_fd(int &fd) {
  if (fd >= 0) ::close(fd);
  fd = -1;
}
void Bridge::set_allowed_ip(const std::string &ip) { allowed_ = inet_addr(ip.c_str()); }

void Bridge::on_connected() {
  pending_ = wake_ = false;
  claim_failed_ = false;
  if (usb_host_interface_claim(handle_, device_handle_, 0, 0) != ESP_OK) {
    claim_failed_ = true;
    ESP_LOGE(TAG, "USB interface 0 unavailable");
    return;
  }
  attached = true;
  fault_ = false;
  status_ = -1;
  last_poll_ = millis() - 5000;
  retry_ = millis() - 3000;
  ESP_LOGI(TAG, "Samsung USB connected");
}
void Bridge::on_disconnected() {
  drop_fd(server_);
  if (client_ >= 0) finish_("USB getrennt");
  if (attached) {
    usb_host_endpoint_halt(device_handle_, OUT_EP);
    usb_host_endpoint_flush(device_handle_, OUT_EP);
    usb_host_interface_release(handle_, device_handle_, 0);
  }
  attached = claim_failed_ = false;
  status_ = -1;
  usb_host::USBClient::on_disconnected();
}
Bridge::Display Bridge::display() const {
  if (claim_failed_) return {"USB-Schnittstelle belegt", 0xFF0000};
  if (wake_requested()) return {"Einschalten angefordert", 0xFF6000};
  if (!attached) return {"USB getrennt", 0x400080};
  if (fault_) return {"USB-Fehler, Drucker neu verbinden", 0xFF0000};
  if (server_ < 0) return {"Druckport nicht verfügbar", 0xFF0000};
  const int s = status();
  if (s >= 0 && (s & 0x20)) return {"Papier leer", 0xFF0000};
  if (s >= 0 && !(s & 0x08)) return {"Druckerfehler", 0xFF0000};
  if (printing()) return {"Datenübertragung", 0x0080FF};
  if (s < 0) return {"USB verbunden, Status unbekannt", 0x401000};
  if (!(s & 0x10)) return {"Offline", 0x401000};
  return {"Bereit", 0x00FF00};
}
void Bridge::poll_status_() {
  last_poll_ = millis();
  if (!control_transfer(0xA1, 1, 0, 0, [this](const usb_host::TransferStatus &s) {
        status_ = (s.success && s.data_len >= 9) ? int(s.data[8]) : -1;
      }, std::vector<uint8_t>(1))) status_ = -1;
}
bool Bridge::listen_() {
  retry_ = millis();
  server_ = ::socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
  if (server_ < 0) return false;
  int reuse = 1;
  ::setsockopt(server_, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse));
  sockaddr_in addr{};
  addr.sin_family = AF_INET;
  addr.sin_port = htons(9100);
  addr.sin_addr.s_addr = INADDR_ANY;
  if (fcntl(server_, F_SETFL, O_NONBLOCK) < 0 ||
      ::bind(server_, reinterpret_cast<sockaddr *>(&addr), sizeof(addr)) < 0 ||
      ::listen(server_, 1) < 0) {
    ESP_LOGE(TAG, "Cannot listen on 9100, errno %d", errno);
    drop_fd(server_);
    return false;
  }
  ESP_LOGI(TAG, "RAW 9100 ready");
  return true;
}
void Bridge::finish_(const char *error) {
  if (received_) {
    last_poll_ = millis() - 5000;  // Refresh GET_PORT_STATUS at the next idle loop.
    duration = millis() - started_;
    bytes_last = received_;
    result = error ? error : "USB übertragen";
    if (error) ++errors;
    else ++ok;
    ESP_LOGI(TAG, "%s, %u B, %u ms", result, unsigned(bytes_last), unsigned(duration));
    if (error) {
      // A partial SPL stream must not be joined to another document.
      fault_ = true;
      status_ = -1;
      drop_fd(server_);
      struct linger rst{1, 0};
      ::setsockopt(client_, SOL_SOCKET, SO_LINGER, &rst, sizeof(rst));
    }
  }
  drop_fd(client_);
  fast_.stop();
}
bool Bridge::send_block_(size_t length) {
  return transfer_out(OUT_EP, [this, length](const usb_host::TransferStatus &s) {
    if (!s.success || s.data_len != length) failed_ = true;
  }, block_, length);
}
// A heartbeat contains no document or user data. Never take print bytes on UDP.
void Bridge::watch_queue_() {
  const uint32_t now = millis();
  if (now - check_ms_ < 250) return;
  check_ms_ = now;
  if (pending_ && now - last_notice_ > 11000) pending_ = wake_ = false;
  if (notice_ < 0) {
    notice_ = ::socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    if (notice_ < 0) return;
    sockaddr_in local{};
    local.sin_family = AF_INET;
    local.sin_port = htons(9101);
    if (fcntl(notice_, F_SETFL, O_NONBLOCK) < 0 ||
        ::bind(notice_, reinterpret_cast<sockaddr *>(&local), sizeof(local)) < 0) {
      drop_fd(notice_);
      return;
    }
  }
  for (int i = 0; i < 4; ++i) {
    sockaddr_in peer{};
    socklen_t len = sizeof(peer);
    char data[16]{};
    int n = ::recvfrom(notice_, data, sizeof(data), 0, reinterpret_cast<sockaddr *>(&peer), &len);
    if (n < 0) break;
    if (peer.sin_addr.s_addr != allowed_ || n != 5) continue;
    const std::string msg(data, n);
    if (msg == "MX1:0") pending_ = wake_ = false;
    if (msg != "MX1:1") continue;
    if (!pending_) first_notice_ = now;
    pending_ = true;
    last_notice_ = now;
    if (now - first_notice_ >= 4000 && !attached) wake_ = true;
  }
  if (attached || claim_failed_) pending_ = wake_ = false;
}
void Bridge::loop() {
  process_usb_events_();
  watch_queue_();
  if (!attached || fault_) return;
  uint32_t now = millis();
  if (server_ < 0 && (now - retry_ < 3000 || !listen_())) return;
  if (client_ < 0) {
    sockaddr_in peer{};
    socklen_t len = sizeof(peer);
    client_ = ::accept(server_, reinterpret_cast<sockaddr *>(&peer), &len);
    if (client_ < 0) {
      if (now - last_poll_ >= 5000 && !get_trq_in_use()) poll_status_();
      return;
    }
    if (peer.sin_addr.s_addr != allowed_ || fcntl(client_, F_SETFL, O_NONBLOCK) < 0) {
      ++denied;
      drop_fd(client_);
      return;
    }
    received_ = used_ = 0;
    failed_ = eof_ = terminated_ = false;
    started_ = progress_ = now;
    fast_.start();
  }
  if (failed_) return finish_("USB-Fehler");
  if (now - progress_ > (received_ ? 90000U : 10000U)) return finish_("Zeitüberschreitung");
  // USBClient copies each submitted block. Its slot stays busy through callback completion.
  for (int i = 0; i < 4 && __builtin_popcount(get_trq_in_use()) < 4; ++i) {
    if (failed_) return finish_("USB-Fehler");
    if (!eof_) {
      int n = ::recv(client_, block_ + used_, sizeof(block_) - used_, 0);
      if (n < 0) {
        if (errno == EWOULDBLOCK || errno == EAGAIN || errno == EINTR) return;
        return finish_("TCP-Abbruch");
      }
      if (!n) eof_ = true;
      else {
        progress_ = now;
        used_ += n;
        received_ += n;
        if (used_ < sizeof(block_)) return;
      }
    }
    if (used_) {
      if (!send_block_(used_)) return finish_("USB-Sendefehler");
      used_ = 0;
    }
    if (eof_) {
      // End a stream aligned to the endpoint packet size with a zero-length packet.
      if (!terminated_ && received_ && !(received_ % 64) && !send_block_(0))
        return finish_("USB-Endpaket fehlgeschlagen");
      terminated_ = true;
      if (!get_trq_in_use()) finish_(failed_ ? "USB-Fehler" : nullptr);
      return;
    }
  }
}
}
