#include <stdint.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API
#endif
/* Regular BB graph, check-major edge indexing. No fast-math. */
API int bp(const uint8_t *s,const int64_t *vn,int n,int m,int dv,int dc,double prior,int limit,double base,double scale,int adaptive,int record,int64_t *err,double *post,double *history,int *iters){
 int E=m*dc; double *cv=calloc(E,sizeof(double)),*vc=calloc(E,sizeof(double)),*prev=calloc(E,sizeof(double)),*alpha=malloc(E*sizeof(double)),*vals=malloc(dc*sizeof(double)); int *parity=calloc(m,sizeof(int));
 if(!cv||!vc||!prev||!alpha||!vals||!parity){free(cv);free(vc);free(prev);free(alpha);free(vals);free(parity);return -1;}
 int ok=0;for(int e=0;e<E;e++)alpha[e]=base;
 for(int t=1;t<=limit;t++){
  for(int j=0;j<n;j++){double sum=0;for(int k=0;k<dv;k++)sum+=cv[vn[j*dv+k]];double total=prior+sum;for(int k=0;k<dv;k++){int e=vn[j*dv+k];vc[e]=total-cv[e];}}
  for(int i=0;i<m;i++){double prod=1;for(int a=0;a<dc;a++){vals[a]=tanh(vc[i*dc+a]/2);prod*=vals[a];}
   for(int a=0;a<dc;a++){int e=i*dc+a;double term=1;if(fabs(vals[a])>=1e-9)term=prod/vals[a];else for(int b=0;b<dc;b++)if(a!=b)term*=vals[b];term=fmin(.999999,fmax(-.999999,term));double new=scale*(s[i]?-1.:1.)*2*atanh(term),d=new-cv[e];if(adaptive){if(prev[e]*d<0)alpha[e]=fmax(.5,alpha[e]*.85);else if(prev[e]*d>0)alpha[e]=fmin(1.,alpha[e]*1.15);prev[e]=d;}cv[e]=alpha[e]*new+(1-alpha[e])*cv[e];}}
  memset(parity,0,m*sizeof(int));for(int j=0;j<n;j++){double sum=0;for(int k=0;k<dv;k++)sum+=cv[vn[j*dv+k]];post[j]=prior+sum;err[j]=post[j]<0;if(err[j])for(int k=0;k<dv;k++)parity[vn[j*dv+k]/dc]^=1;}
  if(record)memcpy(history+(size_t)(t-1)*n,post,n*sizeof(double));*iters=t;ok=1;for(int i=0;i<m;i++)if(parity[i]!=s[i])ok=0;if(ok)break;
 }
 free(cv);free(vc);free(prev);free(alpha);free(vals);free(parity);return ok;
}
