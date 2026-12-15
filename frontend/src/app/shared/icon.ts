import { Component, input } from "@angular/core";
@Component({
  selector: "t-icon",
  standalone: true,
  template:
    '<img [src]="\'/icons/\'+name()+\'.svg\'" alt="" aria-hidden="true" width="20" height="20">',
  styles:
    ":host{display:inline-flex;flex-shrink:0}img{display:block;width:var(--icon-size,20px);height:var(--icon-size,20px)}",
})
export class Icon {
  name = input("circle");
}
