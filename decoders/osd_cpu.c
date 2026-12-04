#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API
#endif
API int osd(const uint8_t *h,const uint8_t *s,const int64_t *order,int m,int n,int64_t *out){
 int w=(n+1+63)/64,r=0; uint64_t *a=calloc((size_t)m*w,sizeof(uint64_t)); int *p=malloc(m*sizeof(int));
 if(!a||!p){free(a);free(p);return -2;}
 #define BIT(i,j) ((a[(size_t)(i)*w+(j)/64]>>((j)%64))&1ULL)
 for(int i=0;i<m;i++){for(int j=0;j<n;j++) if(h[(size_t)i*n+order[j]]) a[(size_t)i*w+j/64]|=1ULL<<(j%64); if(s[i])a[(size_t)i*w+n/64]|=1ULL<<(n%64);}
 memset(out,0,n*sizeof(int64_t));
 for(int j=0;j<n&&r<m;j++){int k=r;while(k<m&&!BIT(k,j))k++;if(k==m)continue;
 for(int z=0;z<w;z++){uint64_t t=a[(size_t)r*w+z];a[(size_t)r*w+z]=a[(size_t)k*w+z];a[(size_t)k*w+z]=t;}
 for(int i=0;i<m;i++)if(i!=r&&BIT(i,j))for(int z=0;z<w;z++)a[(size_t)i*w+z]^=a[(size_t)r*w+z];p[r++]=j;}
 for(int i=r;i<m;i++)if(BIT(i,n)){free(a);free(p);return -1;}
 for(int i=0;i<r;i++)out[order[p[i]]]=BIT(i,n);free(a);free(p);return 0;
}
