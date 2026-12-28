import {
  Mesh,
  OrthographicCamera,
  PlaneGeometry,
  Scene,
  ShaderMaterial,
  WebGLRenderer,
  WebGLRenderTarget,
  RepeatWrapping,
  type IUniform,
} from 'three';

// Estimated optical depths for a clear afternoon below a broken cumulus layer.
// Store only the upper hemisphere. The ground and distant ridges move with the eye.
export async function panorama(
  renderer: WebGLRenderer,
  phone: boolean,
  uniforms: Record<string, IUniform>,
  pause: () => Promise<void>,
) {
  const width = phone ? 2048 : 4096;
  const target = new WebGLRenderTarget(width, width / 4, { depthBuffer: false });
  target.texture.wrapS = RepeatWrapping;
  const camera = new OrthographicCamera(-1, 1, 1, -1, 0, 2);
  const scene = new Scene();
  const material = new ShaderMaterial({
    uniforms: { ...uniforms, steps: { value: phone ? 16 : 26 } },
    vertexShader: `
    varying vec2 angles;
    void main(){angles=uv;gl_Position=vec4(position.xy,0.,1.);}
  `,
    fragmentShader: `
    uniform vec3 sun;uniform float steps;
    uniform sampler2D grain;
    varying vec2 angles;
    float noise3(vec3 point){
      vec3 cell=floor(point),part=fract(point);
      part=part*part*(3.-2.*part);
      vec2 uv=cell.xz+cell.y*vec2(37.,17.)+part.xz+.5;
      return mix(textureLod(grain,uv/256.,0.).r,textureLod(grain,(uv+vec2(37.,17.))/256.,0.).r,part.y);
    }
    float vapour(vec3 point){
      vec3 p=point*vec3(1.29,1.83,1.29);
      float shape=noise3(p)*.52+noise3(p*2.04)*.26+noise3(p*4.15)*.13+noise3(p*8.4)*.062+noise3(p*17.)*.028;
      float cap=max(0.,point.y-2.29);
      return max(0.,shape-.548-1.24*cap*cap)*smoothstep(2.12,2.18,point.y);
    }
    void main(){
      float altitude=angles.y*1.5707963,azimuth=angles.x*6.2831853;
      vec3 ray=vec3(sin(azimuth)*cos(altitude),sin(altitude),cos(azimuth)*cos(altitude));
      float cosine=dot(ray,sun),high=ray.y;
      float mass=1./sqrt(high*high+.004);
      vec3 optical=vec3(.048,.105,.23);
      vec3 extinction=exp(-mass*(optical+.036));
      float mie=.36/pow(1.64-1.6*cosine,1.5);
      vec3 sky=(1.-extinction)*(.49+.19*cosine*cosine+.065*mie)+vec3(.011,.044,.115);
      sky=sqrt(sky);
      vec3 haze=mix(vec3(.82,.85,.86),vec3(1.,.89,.72),pow(max(0.,cosine),4.));
      sky=mix(haze,sky,smoothstep(.0,.32,high));
      vec3 ice=ray*9./(high+.03)*vec3(.75,1.,3.8);
      sky+=.058*smoothstep(.07,.32,high)*smoothstep(.58,.96,noise3(ice)*.72+.28*noise3(ice*2.5));
      float pass=1.;
      vec3 light=vec3(0.);

      float stride=.65/steps/max(.04,high);
      vec3 point=ray*2.12/max(.04,high);
      for(int i=0;i<int(steps);i++){
        float density=vapour(point);
        if(density>0.){
          float shadow=vapour(point+sun*.22)+.56*vapour(point+sun*.46);
          float opacity=1.-exp(-density*stride*56.);
          vec3 bounce=mix(vec3(.395,.46,.55),vec3(.73,.76,.82),smoothstep(2.18,2.57,point.y));
          vec3 direct=vec3(.52,.475,.39)*exp(-shadow*9.);
          light+=pass*opacity*(bounce+direct);
          pass*=1.-opacity;
          if(pass<.015)break;
        }
        point+=ray*stride;
      }
      vec3 color=mix(sky,light+sky*pass,smoothstep(.033,.18,high));
      color+=vec3(1.,.78,.49)*(.09*pow(max(0.,cosine),9.)+.49*pow(max(0.,cosine),290.)+smoothstep(.99991,.99998,cosine));
      gl_FragColor=vec4(color,1.);
    }`,
  });
  const quad = new Mesh(new PlaneGeometry(2, 2), material);
  scene.add(quad);
  await renderer.compileAsync(scene, camera);
  target.scissorTest = true;
  for (let i = 0; i < 16; i++) {
    const previous = renderer.getRenderTarget();
    target.scissor.set((i * width) / 16, 0, width / 16, width / 4);
    renderer.setRenderTarget(target);
    renderer.render(scene, camera);
    renderer.setRenderTarget(previous);
    await pause();
  }
  quad.geometry.dispose();
  material.dispose();
  return target;
}
