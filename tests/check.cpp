#include "printbridge_mx.h"
#include <arpa/inet.h>
#include <unistd.h>
#include <cassert>
#include <fstream>
#include <iostream>
struct Test: esphome::printbridge_mx::Bridge {
  using Bridge::on_connected;
  using Bridge::on_disconnected;
};
int dial(){
  int fd=socket(AF_INET,SOCK_STREAM,0);
  sockaddr_in a{};a.sin_family=AF_INET;a.sin_port=htons(9100);a.sin_addr.s_addr=inet_addr("127.0.0.1");
  if(connect(fd,(sockaddr*)&a,sizeof(a))!=0){close(fd);return -1;}return fd;
}
int main(){
  Test t; t.set_allowed_ip("192.0.2.1");t.on_connected();t.loop();assert(t.status()==24);
  auto expect = [&](const char *text, uint32_t color) {
    auto state = t.display();
    assert(std::string(state.text) == text && state.color == color);
  };
  expect("Bereit", 0x00FF00);
  t.port_status=0x38; now_ms+=5000; t.loop(); expect("Papier leer", 0xFF0000);
  t.on_disconnected(); assert(t.status()==-1); expect("USB getrennt", 0x400080);
  t.poll_failed=true; t.on_connected(); t.loop();
  expect("USB verbunden, Status unbekannt", 0x401000);
  t.poll_failed=false;
  t.port_status=0x10; now_ms+=5000; t.loop(); expect("Druckerfehler", 0xFF0000);
  t.port_status=0x08; now_ms+=5000; t.loop(); expect("Offline", 0x401000);
  t.port_status=0x18; now_ms+=5000; t.loop();
  int fd=dial(); assert(fd>=0);t.loop();assert(t.denied==1);close(fd);
  t.set_allowed_ip("127.0.0.1");
  std::vector<uint8_t> in(42988); for(unsigned i=0;i<in.size();++i) in[i]=(i*37)%256;
  for(unsigned n: {0,1,63,64,65,1023,1024,1025,4096,42988}) {
    unsigned before=t.ok;t.sent.clear();t.zlp=0;
    fd=dial();assert(fd>=0);t.loop();
    for(unsigned k=0;k<n;){int len=std::min(n-k,137U);assert(send(fd,in.data()+k,len,0)==len);k+=len;t.loop();}
    if(n==1) {
      expect("Datenübertragung", 0x0080FF);
      t.port_status=0x38;
    }
    shutdown(fd,SHUT_WR);
    for(int i=0;i<1000;i++)t.loop();
    if(n==1) {
      expect("Papier leer", 0xFF0000);
      t.port_status=0x18; now_ms+=5000; t.loop();
    }
    assert(t.ok==before+!!n); assert(t.sent==std::vector<uint8_t>(in.begin(),in.begin()+n));
    assert(t.zlp==(n>0 && n%64==0));close(fd);
    std::cout<<n<<" bytes OK\n";
  }
  t.fail=true; fd=dial();assert(fd>=0);send(fd,in.data(),1024,0);shutdown(fd,SHUT_WR);
  for(int i=0;i<100;i++)t.loop();
  assert(t.errors==1 && dial()<0);close(fd);
  assert(t.status()==-1); expect("USB-Fehler, Drucker neu verbinden", 0xFF0000);
  t.on_disconnected();t.fail=false;t.on_connected();t.loop();
  fd=dial();assert(fd>=0);send(fd,in.data(),50,0);t.loop();assert(t.printing());now_ms+=91000;t.loop();assert(t.errors==2);close(fd);
  t.on_disconnected();assert(t.status()==-1 && dial()<0);
  std::cout<<"ACL, USB failure, recovery, timeout and disconnect OK\n";
  int udp=socket(AF_INET,SOCK_DGRAM,0);
  sockaddr_in target{};target.sin_family=AF_INET;target.sin_port=htons(9101);
  target.sin_addr.s_addr=inet_addr("127.0.0.1");
  auto notice=[&](const char *s){
    assert(sendto(udp,s,5,0,(sockaddr*)&target,sizeof(target))==5);
    now_ms+=2000;t.loop();
  };
  t.set_allowed_ip("192.0.2.1");
  for(int i=0;i<4;i++)notice("MX1:1");
  assert(!t.wake_requested());
  t.set_allowed_ip("127.0.0.1");
  notice("MX1:1");notice("MX1:1");assert(!t.wake_requested());
  notice("MX1:1");assert(t.wake_requested());
  expect("Einschalten angefordert", 0xFF6000);
  notice("MX1:0");assert(!t.wake_requested());
  for(int i=0;i<3;i++)notice("MX1:1");
  assert(t.wake_requested());now_ms+=12000;t.loop();assert(!t.wake_requested());
  claim_result=1; t.on_connected();
  for(int i=0;i<4;i++)notice("MX1:1");
  assert(!t.wake_requested()); expect("USB-Schnittstelle belegt", 0xFF0000);
  t.on_disconnected(); claim_result=0;
  t.on_connected();
  for(int i=0;i<4;i++)notice("MX1:1");
  assert(!t.wake_requested());close(udp);t.on_disconnected();
  std::cout<<"Wake, ACL, expiry, cancellation and USB interlock OK\n";
}
