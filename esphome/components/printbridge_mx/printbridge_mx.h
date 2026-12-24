#pragma once
#include "esphome/components/usb_host/usb_host.h"
#include <atomic>
#include <string>

namespace esphome::printbridge_mx {
class Bridge : public usb_host::USBClient {
 public:
  using usb_host::USBClient::USBClient;
  void loop() override;
  void set_allowed_ip(const std::string &ip);
  bool wake_requested() const { return wake_ && !attached && !claim_failed_; }
  bool fault() const { return fault_; }
  bool attached{false};
  bool printing() const { return client_ >= 0 && received_ != 0; }
  int status() const { return attached && !fault_ ? status_.load() : -1; }
  struct Display { const char *text; uint32_t color; };
  Display display() const;
  const char *state_text() const { return display().text; }
  const char *result{"Noch keine Daten"};
  uint32_t ok{}, errors{}, bytes_last{}, duration{}, denied{};

 protected:
  void on_connected() override;
  void on_disconnected() override;
  bool listen_();
  void finish_(const char *error);
  void poll_status_();
  void watch_queue_();
  int notice_{-1};
  uint32_t last_notice_{}, check_ms_{}, first_notice_{};
  bool pending_{}, wake_{};
  bool send_block_(size_t length);
  HighFrequencyLoopRequester fast_;
  uint32_t allowed_{}, started_{}, progress_{}, received_{}, last_poll_{}, retry_{};
  int server_{-1}, client_{-1};
  std::atomic<int> status_{-1};
  std::atomic<bool> failed_{false};
  bool claim_failed_{}, eof_{}, terminated_{}, fault_{};
  uint8_t block_[1024]{};
  size_t used_{};
};
}
