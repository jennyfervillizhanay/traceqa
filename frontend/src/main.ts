import { bootstrapApplication } from "@angular/platform-browser";
import { provideHttpClient, withInterceptors } from "@angular/common/http";
import { provideRouter } from "@angular/router";
import { App } from "./app/app";
import { routes } from "./app/routes";
import { csrfInterceptor } from "./app/core/api";
bootstrapApplication(App, {
  providers: [
    provideHttpClient(withInterceptors([csrfInterceptor])),
    provideRouter(routes),
  ],
}).catch(console.error);
