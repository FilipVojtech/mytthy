#include <wayland-client.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include "fake-input-client.h"
static struct org_kde_kwin_fake_input *input;
static void global(void *data, struct wl_registry *r, uint32_t name, const char *interface, uint32_t version) {
 if (!strcmp(interface,"org_kde_kwin_fake_input")) input=wl_registry_bind(r,name,&org_kde_kwin_fake_input_interface,version<5?version:5);
}
static void removed(void *data,struct wl_registry*r,uint32_t name){}
static const struct wl_registry_listener listener={global,removed};
int main(int argc,char **argv){
 struct wl_display*d=wl_display_connect(NULL); if(!d)return 2;
 struct wl_registry*r=wl_display_get_registry(d);wl_registry_add_listener(r,&listener,NULL);wl_display_roundtrip(d);
 if(!input){fprintf(stderr,"fake input unavailable\n");return 3;}
 org_kde_kwin_fake_input_authenticate(input,"mytthy verification","Isolated KWin test input");wl_display_roundtrip(d);
 for(int i=1;i<argc;){
  char *op=argv[i++];
  if(!strcmp(op,"key")&&i+1<argc){int code=atoi(argv[i++]);int state=atoi(argv[i++]);org_kde_kwin_fake_input_keyboard_key(input,code,state);}
  else if(!strcmp(op,"move")&&i+1<argc){double x=atof(argv[i++]),y=atof(argv[i++]);org_kde_kwin_fake_input_pointer_motion_absolute(input,wl_fixed_from_double(x),wl_fixed_from_double(y));}
  else if(!strcmp(op,"button")&&i+1<argc){int code=atoi(argv[i++]);int state=atoi(argv[i++]);org_kde_kwin_fake_input_button(input,code,state);}
  else if(!strcmp(op,"wheel")&&i<argc){double value=atof(argv[i++]);org_kde_kwin_fake_input_axis(input,0,wl_fixed_from_double(value));}
  else if(!strcmp(op,"wait")&&i<argc){wl_display_roundtrip(d);usleep(atoi(argv[i++])*1000);}
  else return 4;
  wl_display_roundtrip(d);
 }
 wl_display_roundtrip(d);wl_display_disconnect(d);return 0;
}
