// Shared by the fixed flight loop and the bank 4 encounters.
extern volatile uint8_t serpents_broken, drones_shot, boss_hp, stage, phase;
extern volatile uint8_t aim_x,aim_y,trigger;
extern uint8_t px,py,broken;
void miss(void);
void explode(uint8_t x,uint8_t y);
uint8_t impact(uint8_t x,uint8_t y,uint8_t age,uint8_t radius);
#ifdef __SDCC
void stamp(const uint8_t *stream,uint16_t layers) __naked;
void segment(uint16_t from,uint16_t to) __naked;
#endif
void serpent(uint8_t t) BANKED;
void wheel(uint8_t t) BANKED;
void darkened(void);

extern volatile uint8_t drawn_links;
extern uint8_t back, priority_count[2];
void erase_links(void) BANKED;
