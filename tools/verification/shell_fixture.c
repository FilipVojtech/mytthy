#define _GNU_SOURCE
#include <dlfcn.h>
#include <pwd.h>
#include <stdlib.h>
#include <unistd.h>
#include <stdio.h>
static _Thread_local int thread_number;
int getpwuid_r(uid_t uid, struct passwd *pwd, char *buf, size_t len, struct passwd **out){
 static int (*real)(uid_t,struct passwd*,char*,size_t,struct passwd**);
 if(!real) real=dlsym(RTLD_NEXT,"getpwuid_r");
 if(getenv("MYTTHY_TEST_LOG_THREADS"))fprintf(stderr,"MYTTHY_TEST_ACCOUNT_THREAD %d\n",thread_number);
 const char *delay=getenv("MYTTHY_TEST_LOOKUP_DELAY_MS"); if(delay)usleep(atoi(delay)*1000);
 int result=real(uid,pwd,buf,len,out);
 const char *shell=getenv("MYTTHY_TEST_SHELL");
 const char *shell_file=getenv("MYTTHY_TEST_SHELL_FILE");
 static _Thread_local char path[4096];
 if(shell_file){FILE *f=fopen(shell_file,"r");if(f){size_t n=fread(path,1,sizeof(path)-1,f);path[n]=0;fclose(f);shell=path;}}
 if(!result&&*out&&shell)pwd->pw_shell=(char*)shell;
 return result;
}
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <errno.h>
struct start_args {void *(*run)(void*);void *arg;int number;};
static _Atomic int thread_count;
static void *start_logged(void *arg){struct start_args a=*(struct start_args*)arg;free(arg);thread_number=a.number;return a.run(a.arg);}
int pthread_create(pthread_t *thread,const pthread_attr_t *attr,void *(*start)(void*),void *arg){
 static int (*real)(pthread_t*,const pthread_attr_t*,void *(*)(void*),void*);
 if(!real)real=dlsym(RTLD_NEXT,"pthread_create");
 int number=atomic_fetch_add(&thread_count,1)+1;
 const char *fail=getenv("MYTTHY_TEST_FAIL_THREAD");if(fail&&atoi(fail)==number)return EAGAIN;
 struct start_args *a=malloc(sizeof(*a));if(!a)return ENOMEM;
 *a=(struct start_args){start,arg,number};int result=real(thread,attr,start_logged,a);if(result)free(a);return result;
}
