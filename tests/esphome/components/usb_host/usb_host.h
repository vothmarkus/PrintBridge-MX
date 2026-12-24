#pragma once
#include <vector>
#include <functional>
#include <deque>
#include <cstdint>
#define ESP_LOGE(...)
#define ESP_LOGI(...)
#define ESP_OK 0
inline unsigned now_ms = 10000;
inline unsigned millis(){return now_ms;}
inline int claim_result = 0;
inline int usb_host_interface_claim(int,int,int,int){return claim_result;}
inline void usb_host_interface_release(int,int,int){}
inline void usb_host_endpoint_halt(int,int){}
inline void usb_host_endpoint_flush(int,int){}
namespace esphome {
struct HighFrequencyLoopRequester { void start(){} void stop(){} };
namespace usb_host {
struct TransferStatus {uint8_t *data; size_t data_len; bool success;};
struct USBClient {
  int handle_{},device_handle_{},zlp{};
  bool fail{}, poll_failed{};
  uint8_t port_status{24};
  std::deque<std::function<void()>> callbacks;
  std::vector<uint8_t> sent;
  virtual void on_connected(){} virtual void on_disconnected(){} virtual void loop(){}
  void process_usb_events_(){if(!callbacks.empty()){callbacks.front()();callbacks.pop_front();}}
  unsigned get_trq_in_use(){return (1<<callbacks.size())-1;}
  template<class F> bool control_transfer(int,int,int,int,F f,std::vector<uint8_t>){
    uint8_t b[9]{}; b[8]=port_status; f({b,9,!poll_failed});return true;
  }
  template<class F> bool transfer_out(int ep,F f,uint8_t *b,size_t n){
    if(ep!=2 || n>1024)return false;
    if(!n)zlp++;
    sent.insert(sent.end(),b,b+n);
    callbacks.push_back([this,n,f](){f({nullptr,n,!fail});});return true;
  }
};
}}
