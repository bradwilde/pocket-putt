// Collisions use the same phase and footprint as the course sprite. Both
// the bank preview and the live trajectory sample this routine.
enum { CLEAR_PATH, REBOUND, SPLASH, DEEP_SAND, LONG_GRASS, TRANSFERRED };
static const int8_t bridge_center[]={-6,-3,0,3,6,3,0,-3};
static const int8_t axis_x[]={8,7,6,3,0,-3,-6,-7};
static const int8_t axis_y[]={0,3,6,7,8,7,6,3};
static const uint8_t tangent_angle[]={0,11,23,34,45,56,68,79};
static uint8_t contact(trajectory_t *p, uint8_t frame) {
    int16_t x=(p->x>>7)-feature.x, y=(p->y>>7)-feature.y;
    if (x < -12 || x > 11 || y < -8 || y > 7) {
        p->latched=FALSE;
        return CLEAR_PATH;
    }
    uint8_t ax=x<0?-x:x, ay=y<0?-y:y;
    if (feature.kind==TUNNEL) {
        if (ax<7 && ay<5) {
            p->x=Q(feature.exit_x);
            p->y=Q(feature.exit_y);
            p->close_contacts=0;
            return TRANSFERRED;
        }
    } else if (feature.kind==SLOPE) {
        // A rightward grade curves left-going and right-going shots alike.
        if (!(++p->grade & 1) && p->angle) {
            heading(p,p->angle<=90 ? p->angle-1u : p->angle==179 ? 0 : p->angle+1u);
        }
    } else if (feature.kind==MILL_GATE || feature.kind==ROTOR) {
        if (p->latched || ax>9 || ay>7) return CLEAR_PATH;
        int16_t along=x*axis_x[frame]+y*axis_y[frame];
        int16_t across=y*axis_x[frame]-x*axis_y[frame];
        uint8_t face=tangent_angle[frame];
        if (across < -19 || across > 19) {
            if (feature.kind==ROTOR || along < -19 || along > 19) return CLEAR_PATH;
            face+=45;
        }
        int16_t reflected=(int16_t)face*2-p->angle;
        if (reflected<0) reflected+=180;
        else if (reflected>=180) reflected-=180;
        heading(p,(uint8_t)reflected);
        p->latched=TRUE;
        return REBOUND;
    } else if (ax+ay*2u<=16 && ay<=7) {
        if (feature.kind==SAND) return DEEP_SAND;
        if (feature.kind==ROUGH) return LONG_GRASS;
        if (feature.kind==BRIDGE && x>=bridge_center[frame]-4 && x<=bridge_center[frame]+3)
            return CLEAR_PATH;
        return SPLASH;
    }
    return CLEAR_PATH;
}
