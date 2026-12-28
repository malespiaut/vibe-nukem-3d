// "Build Engine & Tools" Copyright (c) 1993-1997 Ken Silverman
// Ken Silverman's official web site: "http://www.advsys.net/ken"
// See the included license file "BUILDLIC.TXT" for license info.
// This file has been modified from Ken Silverman's original release

/* DDOI - This file is an attempt to reimplement a_nasm.asm in C */
/* FCS: However did that work: This is far from perfect but you have my eternal respect !!! */

#include "platform.h"
#include "plat_types.h"
#include "build.h"
#include "draw.h"

uint8_t  *transluc = NULL;

static int transrev = 0;


#define shrd(a,b,c) (((b)<<(32-(c))) | ((a)>>(c)))
#define shld(a,b,c) (((b)>>(32-(c))) | ((a)<<(c)))















/* ---------------  WALLS RENDERING METHOD (USED TO BE HIGHLY OPTIMIZED ASSEMBLY) ----------------------------*/
extern int32_t asm1;
extern intptr_t asm2;
extern uint8_t *asm3;
extern int32_t asm4;

static uint8_t machxbits_al;
static uint8_t bitsSetup;
static uint8_t * textureSetup;
void sethlinesizes(int32_t i1, int32_t _bits, uint8_t * textureAddress)
{
    machxbits_al = i1;
    bitsSetup = _bits;
    textureSetup = textureAddress;
} 



// hlineasm4 of A.ASM (RECON: A_MASM/A.ASM:140-367, the branch LIBVER_BUILDREV GE 19960319;
// EXE 1.5 0xb5720, and the same instructions in 1.4 at 0xb45b0 and in 1.3D at 0xa9070).
// A span of up to 8 pixels is exact. A longer one is exact until its address is 3 modulo
// 4 (0 to 3 pixels); from there x keeps its integer bits in the low byte of y, so y and
// its step lose their low 8 bits and every borrow out of that byte takes 256 from y.

// The frame buffer's address in the 1.5 EXE at 320x200 (docs/evidence/README.md, 1c,
// cause 2). A tile drawn to through setviewtotile starts at a multiple of 16 (RECON:
// CACHE1D.C:98, ENGINE.C:4235): its low two bits, all that is read of it, are these too.
#define DOS_FRAMEPLACE 0x18c8038u

// The longest span that is exact throughout: cmp ebp, 8 (EXE 1.5 0xb5724).
#define HLINE_EXACT_MAX 8

// The low byte of a register.
#define LOW_BYTE 0xffu

extern u8 *frameplace;

// The registers esi (x) and edx (y) of hlineasm4.
typedef struct {
    u32 x;
    u32 y;
} hline_pos;

// rol of the EXE: the count is taken modulo 32, and 0 leaves the value.
static u32 rol32(u32 value, u32 count)
{
    u32 n = count & 31u;

    if (n == 0) {
        return value;
    }
    return (value << n) | (value >> (32u - n));
}

// The DOS address of a pixel: the EXE's frame buffer plus the pixel's offset in this one.
// hlineasm4 here and wallscan and maskwallscan of engine.c read its low two bits.
u32 dos_frame_address(const u8 *pixel)
{
    i64 offset = pixel - frameplace;

    assert(offset >= 0);
    assert(offset <= UINT32_MAX);
    return DOS_FRAMEPLACE + (u32)offset;
}

// One pixel with exact coordinates: shr eax, 32-xbits then shld eax, edx, ybits
// (EXE 1.5 0xb5735). x and y then step by asm1 and asm2.
static void hline_exact(hline_pos *pos, u8 *pixel, u32 palette_row)
{
    u32 xbits = machxbits_al & 31u;
    u32 ybits = bitsSetup & 31u;
    u32 index = pos->x >> ((32u - xbits) & 31u);

    // shld by 0 leaves eax as it is; a shift by 32 is not defined here.
    if (ybits != 0) {
        index = (index << ybits) | (pos->y >> (32u - ybits));
    }
    *pixel = globalpalwritten[palette_row | textureSetup[index]];

    pos->x -= (u32)asm1;
    pos->y -= (u32)asm2;
}

// The pixels from an address that is 3 modulo 4 leftwards (EXE 1.5 0xb57ae-0xb58d2).
// x is shifted up by xbits, and the low byte of y becomes that of x >> (32-xbits), x's
// integer bits (A.ASM:222-225). step_x is asm1 rotated left by xbits, its integer bits in
// its low xbits bits; the low byte of step_y is that of step_x, so under 8 xbits it holds
// fraction bits of asm1 too (A.ASM:237-245). y takes the borrow of x. The EXE writes four
// pixels at a time; the order of the writes changes no pixel, so they go one by one.
static void hline_packed(hline_pos pos, u8 *pixel, i32 count, u32 palette_row)
{
    u32 xbits = machxbits_al & 31u;
    u32 ybits = bitsSetup & 31u;
    u32 x = pos.x << xbits;
    u32 y = (pos.y & ~LOW_BYTE) | ((pos.x >> ((32u - xbits) & 31u)) & LOW_BYTE);
    u32 step_x = rol32((u32)asm1, xbits);
    u32 step_y = ((u32)asm2 & ~LOW_BYTE) | (step_x & LOW_BYTE);
    u32 mask = UINT32_MAX >> ((0u - xbits - ybits) & 31u);

    for (i32 i = 0; i < count; i++) {
        u32 borrow = x < step_x;
        u32 index = rol32(y, ybits) & mask;

        *(pixel - i) = globalpalwritten[palette_row | textureSetup[index]];
        x -= step_x;
        y = y - step_y - borrow;
    }
}

// Draws count_less_1+1 pixels of a floor or ceiling row from dest leftwards. The EXE's
// second argument (ebx) is not taken: 0 from hline, -1 from fillpolygon, it only chooses
// whether the steps come from asm1 and asm2 now or from setuphlineasm4, which fillpolygon
// calls with the same asm1 and asm2 (RECON: ENGINE.C:3499, 10316, 10389).
void hlineasm4(i32 count_less_1, i32 shade, u32 y, u32 x, u8 *dest)
{
    hline_pos pos = {0};
    i32 count = count_less_1 + 1;
    u32 palette_row = (u32)shade & ~LOW_BYTE;

    pos.x = x;
    pos.y = y;
    if (!RENDER_DRAW_CEILING_AND_FLOOR) {
        return;
    }

    // A short span is exact throughout (EXE 1.5 0xb5724, 0xb58d4).
    if (count <= HLINE_EXACT_MAX) {
        for (i32 i = 0; i < count; i++) {
            hline_exact(&pos, dest - i, palette_row);
        }
        return;
    }

    // One exact pixel when the DOS address is even, then two when it is 1 modulo 4
    // (EXE 1.5 0xb572d, 0xb575a): the next pixel is then 3 modulo 4.
    if ((dos_frame_address(dest) & 1u) == 0) {
        hline_exact(&pos, dest, palette_row);
        dest -= 1;
        count -= 1;
    }
    if ((dos_frame_address(dest) & 2u) == 0) {
        hline_exact(&pos, dest, palette_row);
        hline_exact(&pos, dest - 1, palette_row);
        dest -= 2;
        count -= 2;
    }

    hline_packed(pos, dest, count, palette_row);
}

static int32_t rmach_eax;
static int32_t rmach_ebx;
static int32_t rmach_ecx;
static int32_t rmach_edx;
static int32_t rmach_esi;
void setuprhlineasm4(int32_t i1, int32_t i2, int32_t i3, int32_t i4, int32_t i5, int32_t i6)
{
    rmach_eax = i1;
    rmach_ebx = i2;
    rmach_ecx = i3;
    rmach_edx = i4;
    rmach_esi = i5;
} 


void rhlineasm4(int32_t i1, uint8_t* texture, int32_t i3, uint32_t i4, uint32_t i5, int32_t dest)
{
    uint32_t ebp = dest - i1;
    uint32_t rmach6b = ebp-1;
    int32_t numPixels;
    
    if (i1 <= 0) return;

    numPixels = i1;
    do {
		
		

	    i3 = ((i3&0xffffff00)|(*texture));
	    i4 -= rmach_eax;
	    ebp = (((i4+rmach_eax) < i4) ? -1 : 0);
	    i5 -= rmach_ebx;
        
	    if ((i5 + rmach_ebx) < i5)
            texture -= (rmach_ecx+1);
	    else
            texture -= rmach_ecx;
        
	    ebp &= rmach_esi;
	    i1 = ((i1&0xffffff00)|(((uint8_t *)i3)[rmach_edx]));

		((uint8_t *)rmach6b)[numPixels] = (i1&0xff);

	    texture -= ebp;
	    numPixels--;
    } while (numPixels);
}

static int32_t rmmach_eax;
static int32_t rmmach_ebx;
static int32_t rmmach_ecx;
static int32_t rmmach_edx;
static int32_t setupTileHeight;
void setuprmhlineasm4(int32_t i1, int32_t i2, int32_t i3, int32_t i4, int32_t tileHeight, int32_t i6)
{
    rmmach_eax = i1;
    rmmach_ebx = i2;
    rmmach_ecx = i3;
    rmmach_edx = i4;
    setupTileHeight = tileHeight;
} 


//FCS: ????
void rmhlineasm4(int32_t i1, intptr_t shade, int32_t colorIndex, int32_t i4, int32_t i5, int32_t dest)
{
    uint32_t ebp = dest - i1;
    uint32_t rmach6b = ebp-1;
    int32_t numPixels;
    
    if (i1 <= 0)
        return;

    numPixels = i1;
    do {

	

	    colorIndex = ((colorIndex&0xffffff00)|(*((uint8_t *)shade)));
	    i4 -= rmmach_eax;
	    ebp = (((i4+rmmach_eax) < i4) ? -1 : 0);
	    i5 -= rmmach_ebx;
        
	    if ((i5 + rmmach_ebx) < i5)
            shade -= (rmmach_ecx+1);
	    else
            shade -= rmmach_ecx;
        
	    ebp &= setupTileHeight;
        
        //Check if this colorIndex is the transparent color (255).
	    if ((colorIndex&0xff) != 255) {
			i1 = ((i1&0xffffff00)|(((uint8_t  *)colorIndex)[rmmach_edx]));
			((uint8_t  *)rmach6b)[numPixels] = (i1&0xff);
	    }
        
	    shade -= ebp;
	    numPixels--;
        
    } while (numPixels);
} 


//Variable used to draw column.
//This is how much you have to skip in the framebuffer in order to be one pixel below.
static int32_t bytesperline;
void setBytesPerLine(int32_t _bytesperline)
{
    bytesperline = _bytesperline;
} 



static uint8_t  mach3_al;

//FCS:  RENDER TOP AND BOTTOM COLUMN
int32_t prevlineasm1(int32_t i1, uint8_t* palette, int32_t i3, int32_t i4, uint8_t  *source, uint8_t  *dest)
{


    if (i3 == 0)
    {
		if (!RENDER_DRAW_TOP_AND_BOTTOM_COLUMN)
            return 0;

	    i1 += i4;
        i4 = ((uint32_t)i4) >> mach3_al;
	    i4 = (i4&0xffffff00) | source[i4];

		*dest = palette[i4];

		

	    return i1;
    } else {
	    return vlineasm1(i1,palette,i3,i4,source,dest);
    }
}


//FCS: This is used to draw wall border vertical lines
int32_t vlineasm1(int32_t vince, uint8_t* palookupoffse, int32_t numPixels, int32_t vplce, uint8_t* texture, uint8_t* dest)
{
    uint32_t temp;

    if (!RENDER_DRAW_WALL_BORDERS)
		return vplce;

    numPixels++;
    while (numPixels)
    {
	    temp = ((uint32_t)vplce) >> mach3_al;
        
	    temp = texture[temp];
      
		*dest = palookupoffse[temp];
	    
		vplce += vince;
	    dest += bytesperline;
	    numPixels--;
    }
    return vplce;
} 


int32_t tvlineasm1(int32_t i1, uint8_t  * texture, int32_t numPixels, int32_t i4, uint8_t  *source, uint8_t  *dest)
{
    uint8_t shiftValue = (globalshiftval & 0x1f);
    
	numPixels++;
	while (numPixels)
	{
		uint32_t temp = i4;
		temp >>= shiftValue;
		temp = source[temp];

	    //255 is the index for transparent color index. Skip drawing this pixel. 
		if (temp != 255)
		{
			uint16_t colorIndex;
            
			colorIndex = texture[temp];
			colorIndex |= ((*dest)<<8);
            
			if (transrev) 
				colorIndex = ((colorIndex>>8)|(colorIndex<<8));
            
			*dest = transluc[colorIndex];
		}
        
		i4 += i1;
        
        //We are drawing a column ?!
		dest += bytesperline;
		numPixels--;
	}
	return i4;
} /* tvlineasm1 */


static uint8_t  tran2shr;
static uint32_t tran2pal_ebx;
static uint32_t tran2pal_ecx;
void setuptvlineasm2(int32_t i1, int32_t i2, int32_t i3)
{
	tran2shr = (i1&0x1f);
	tran2pal_ebx = i2;
	tran2pal_ecx = i3;
} /* */


void tvlineasm2(uint32_t i1, uint32_t i2, uintptr_t i3, uintptr_t i4, uint32_t i5, uintptr_t i6)
{
	uint32_t ebp = i1;
	uint32_t tran2inca = i2;
	uint32_t tran2incb = asm1;
	uintptr_t tran2bufa = i3;
	uintptr_t tran2bufb = i4;
	uintptr_t tran2edi = asm2;
	uintptr_t tran2edi1 = asm2 + 1;

	i6 -= asm2;

	do {
		
		i1 = i5 >> tran2shr;
		i2 = ebp >> tran2shr;
		i5 += tran2inca;
		ebp += tran2incb;
		i3 = ((uint8_t  *)tran2bufa)[i1];
		i4 = ((uint8_t  *)tran2bufb)[i2];
		if (i3 == 255) { // skipdraw1
			if (i4 != 255) { // skipdraw3
				uint16_t val;
				val = ((uint8_t  *)tran2pal_ecx)[i4];
				val |= (((uint8_t  *)i6)[tran2edi1]<<8);

				if (transrev) 
					val = ((val>>8)|(val<<8));

				((uint8_t  *)i6)[tran2edi1] = transluc[val];
			}
		} else if (i4 == 255) { // skipdraw2
			uint16_t val;
			val = ((uint8_t  *)tran2pal_ebx)[i3];
			val |= (((uint8_t  *)i6)[tran2edi]<<8);

			if (transrev) 
                val = ((val>>8)|(val<<8));

			((uint8_t  *)i6)[tran2edi] = transluc[val];
		} else {
			uint16_t l = ((uint8_t  *)i6)[tran2edi]<<8;
			uint16_t r = ((uint8_t  *)i6)[tran2edi1]<<8;
			l |= ((uint8_t  *)tran2pal_ebx)[i3];
			r |= ((uint8_t  *)tran2pal_ecx)[i4];
			if (transrev) {
				l = ((l>>8)|(l<<8));
				r = ((r>>8)|(r<<8));
			}
			((uint8_t  *)i6)[tran2edi] = transluc[l];
			((uint8_t  *)i6)[tran2edi1] =transluc[r];
		}
		i6 += bytesperline;
	} while (i6 > i6 - bytesperline);
	asm1 = i5;
	asm2 = ebp;
} 



static uint8_t  machmv;
int32_t mvlineasm1(int32_t vince, uint8_t* palookupoffse, int32_t i3, int32_t vplce, uint8_t* texture, uint8_t  *dest)
{
    uint32_t temp;

    for(;i3>=0;i3--)
    {
		temp = ((uint32_t)vplce) >> machmv;
	    temp = texture[temp];

	    if (temp != 255) 
		{
			*dest = palookupoffse[temp];
		}

	    vplce += vince;
	    dest += bytesperline;
    }
    return vplce;
}


void setupvlineasm(int32_t i1)
{
    mach3_al = (i1&0x1f);
}

// vlineasm4 of A.ASM (RECON: A_MASM/A.ASM:653-798, the branch LIBVER_BUILDREV GE 19960319;
// EXE 1.5 0xb5b90, and the same instructions in 1.4 at 0xb4a20 and in 1.3D at 0xa94e0).
// Four columns share three registers (A.ASM:689-695): columns 2 and 0 lose the low 9 bits
// of position and step, columns 3 and 1 keep 16 bits of fraction and carry into 2 and 0,
// and vplce[] is written back from that form.

// The low bits of columns 2 and 0 that hold those of columns 3 and 1: and esi, 0fffffe00h
// (EXE 1.5 0xb5c14).
#define VLINE_LOW_BITS 0x1ffu

// The halves of a register.
#define HIGH_HALF 0xffff0000u
#define LOW_HALF 0xffffu

// The registers edx, esi and ebp of vlineasm4. edx: the top 16 fraction bits of columns 3
// and 1; esi: column 2 and the low 9 bits of column 3; ebp: column 0 and the low 9 bits of
// column 1. Columns 3 and 1 are rotated so that their integer bits come lowest.
typedef struct {
    u32 frac31;
    u32 col23;
    u32 col01;
} vline_regs;

// Packs four positions or four steps (A.ASM:697-713 and 723-739, EXE 1.5 0xb5bfd and
// 0xb5c68): rol by 32-shift, then edx, esi and ebp as above.
static vline_regs vline_pack(const i32 value[4], u32 shift)
{
    vline_regs regs = {0};
    u32 rot3 = rol32((u32)value[3], 0u - shift);
    u32 rot1 = rol32((u32)value[1], 0u - shift);

    regs.frac31 = (rot3 & HIGH_HALF) + (rot1 >> 16);
    regs.col23 = ((u32)value[2] & ~VLINE_LOW_BITS) + (rot3 & VLINE_LOW_BITS);
    regs.col01 = ((u32)value[0] & ~VLINE_LOW_BITS) + (rot1 & VLINE_LOW_BITS);
    return regs;
}

// One texel and its palette entry (EXE 1.5 0xb5cda, 0xb5ceb). The EXE's mov cl, [ecx+pal]
// reads at the texel plus the index without its low byte: from texel row 256 on, a later
// row of the palette table or past its end. Here the texel alone is read.
static u8 vline_pixel(u32 index, i32 column)
{
    const u8 *texture = (const u8 *)bufplce[column];
    u8 texel = texture[index];

    return palookupoffse[column][texel];
}

// Steps the registers by one row (EXE 1.5 0xb5cce, 0xb5cd4, 0xb5d02-0xb5d14). add edx then
// adc esi carry out of the fraction of column 3; add dl, adc dh then adc ebp, a 16-bit add,
// out of that of column 1. A carry out of esi or ebp is lost.
static void vline_step(vline_regs *regs, const vline_regs *step)
{
    u32 high = regs->frac31 + (step->frac31 & HIGH_HALF);
    u32 carry_high = high < regs->frac31;
    u32 low = (regs->frac31 & LOW_HALF) + (step->frac31 & LOW_HALF);
    u32 carry_low = low >> 16;

    regs->col23 = regs->col23 + step->col23 + carry_high;
    regs->col01 = regs->col01 + step->col01 + carry_low;
    regs->frac31 = (high & HIGH_HALF) | (low & LOW_HALF);
}

// One row (EXE 1.5 0xb5cc3-0xb5d26): the four indexes are those before the step. All four
// texels are read before the dword write, as there, in case the texture is the buffer.
static void vline_row(vline_regs *regs, const vline_regs *step, u32 shift, u8 *pixel)
{
    u32 mask = (1u << ((0u - shift) & 31u)) - 1u;
    u8 col2 = vline_pixel(regs->col23 >> shift, 2);
    u8 col3 = vline_pixel(regs->col23 & mask, 3);
    u8 col0 = vline_pixel(regs->col01 >> shift, 0);
    u8 col1 = vline_pixel(regs->col01 & mask, 1);

    vline_step(regs, step);
    pixel[0] = col0;
    pixel[1] = col1;
    pixel[2] = col2;
    pixel[3] = col3;
}

// Writes vplce[] back (A.ASM:782-795, EXE 1.5 0xb5d36-0xb5d60): columns 2 and 0 as esi and
// ebp, with the low 9 bits of 3 and 1; column 3's bits under its 16 of fraction are the top
// bits of column 1's fraction; column 1's are 0.
static void vline_unpack(const vline_regs *regs, u32 shift)
{
    u32 col3 = (regs->col23 << shift) + (regs->frac31 >> ((0u - shift) & 31u));
    u32 col1 = (regs->col01 << shift) + ((regs->frac31 & LOW_HALF) << ((shift - 16u) & 31u));

    vplce[2] = (i32)regs->col23;
    vplce[0] = (i32)regs->col01;
    vplce[3] = (i32)col3;
    vplce[1] = (i32)col1;
}

// Draws rows of four wall columns down from framebuffer, the pixel of column 0 (RECON:
// ENGINE.C:2567, 9199). edi runs from -ylookup[count] up by bytesperline and the loop ends
// on the carry of add edi (EXE 1.5 0xb5b91-0xb5b9f, 0xb5d2c-0xb5d34): count rows where
// ylookup[count] is count*bytesperline. The callers pass a count of 1 or more.
void vlineasm4(i32 count, intptr_t framebuffer)
{
    u32 shift = mach3_al & 31u;
    vline_regs step = vline_pack(vince, shift);
    vline_regs regs = vline_pack(vplce, shift);
    u8 *pixel = (u8 *)framebuffer;
    u32 offset = 0u - (u32)ylookup[count];
    u32 carry = 0;

    if (!RENDER_DRAW_WALL_INSIDE) {
        return;
    }

    // Four pixels a row, then edi steps on; its carry ends the loop.
    while (carry == 0) {
        vline_row(&regs, &step, shift, pixel);
        pixel += bytesperline;
        carry = offset + (u32)bytesperline < offset;
        offset += (u32)bytesperline;
    }

    vline_unpack(&regs, shift);
}


void setupmvlineasm(int32_t i1)
{
    //Only keep 5 first bits
    machmv = (i1&0x1f);
} 


void mvlineasm4(int32_t column, intptr_t framebufferOffset)
{
    int i;
    uint32_t temp;
    uintptr_t index = (framebufferOffset + ylookup[column]);
    uint8_t  *dest = (uint8_t *)(-ylookup[column]);

    do {

        for (i = 0; i < 4; i++)
        {
			
	      temp = ((uint32_t)vplce[i]) >> machmv;
	      temp = (((uint8_t *)(bufplce[i]))[temp]);
	      if (temp != 255)
		  {
			  dest[index+i] = palookupoffse[i][temp];
		  }
	      vplce[i] += vince[i];
        }
        dest += bytesperline;

    } while (((uint32_t)dest - bytesperline) < ((uint32_t)dest));
} 
/* END ---------------  WALLS RENDERING METHOD (USED TO BE HIGHLY OPTIMIZED ASSEMBLY) ----------------------------*/





























/* ---------------  SPRITE RENDERING METHOD (USED TO BE HIGHLY OPTIMIZED ASSEMBLY) ----------------------------*/
static int32_t spal_eax;
static int32_t smach_eax;
static int32_t smach2_eax;
static int32_t smach5_eax;
static int32_t smach_ecx;
void setupspritevline(int32_t i1, int32_t i2, int32_t i3, int32_t i4, int32_t i5, int32_t i6)
{
    spal_eax = i1;
    smach_eax = (i5<<16);
    smach2_eax = (i5>>16)+i2;
    smach5_eax = smach2_eax + i4;
    smach_ecx = i3;
} 


void spritevline(int32_t i1, uint32_t i2, int32_t i3, uint32_t i4, uint8_t* source, uint8_t* dest)
{
    

setup:

    i2 += smach_eax;
    i1 = (i1&0xffffff00) | (*source&0xff);
    if ((i2 - smach_eax) > i2) 
		source += smach2_eax + 1;
    else 
		source += smach2_eax;

    while(1) {
        
        i1 = (i1&0xffffff00) | (((uint8_t  *)spal_eax)[i1]&0xff);
        
        *dest = i1;
        
        dest += bytesperline;

        i4 += smach_ecx;
        i4--;
        if (!((i4 - smach_ecx) > i4) && i4 != 0)
            goto setup;
        
        if (i4 == 0) 
            return;
        
        i2 += smach_eax;
        
        i1 = (i1&0xffffff00) | (*source&0xff);
        
        if ((i2 - smach_eax) > i2) 
            source += smach5_eax + 1;
        else 
            source += smach5_eax;
    }
}


static int32_t mspal_eax;
static int32_t msmach_eax;
static int32_t msmach2_eax;
static int32_t msmach5_eax;
static int32_t msmach_ecx;
void msetupspritevline(int32_t i1, int32_t i2, int32_t i3, int32_t i4, int32_t i5, int32_t i6)
{
    mspal_eax = i1;
    msmach_eax = (i5<<16);
    msmach2_eax = (i5>>16)+i2;
    msmach5_eax = smach2_eax + i4;
    msmach_ecx = i3;
} 


void mspritevline(int32_t colorIndex, int32_t i2, int32_t i3, int32_t i4, uint8_t  * source, uint8_t  * dest)
{
 
setup:
    i2 += smach_eax;
    
    colorIndex = (colorIndex&0xffffff00) | (*source&0xff);
    
    if ((i2 - smach_eax) > i2) 
        source += smach2_eax + 1;
    else 
        source += smach2_eax;

	while(1){
    
        //Skip transparent pixels (index=255)
        if ((colorIndex&0xff) != 255)
        {
            colorIndex = (colorIndex&0xffffff00) | (((uint8_t  *)spal_eax)[colorIndex]&0xff);
            
            *dest = colorIndex;
        }
   
        dest += bytesperline;
        i4 += smach_ecx;
        i4--;
    
        if (!((i4 - smach_ecx) > i4) && i4 != 0)
            goto setup;
   
        if (i4 == 0) 
            return;
    
        i2 += smach_eax;
    
        colorIndex = (colorIndex&0xffffff00) | (*source&0xff);
    
        if ((i2 - smach_eax) > i2) 
            source += smach5_eax + 1;
        else 
            source += smach5_eax;
    }
}


uint8_t * tspal;
uint32_t tsmach_eax1;
uint32_t adder;
uint32_t tsmach_eax3;
uint32_t tsmach_ecx;
void tsetupspritevline(uint8_t * palette, int32_t i2, int32_t i3, int32_t i4, int32_t i5)
{
	tspal = palette;
	tsmach_eax1 = i5 << 16;
	adder = (i5 >> 16) + i2;
	tsmach_eax3 = adder + i4;
	tsmach_ecx = i3;
} 


/*
 FCS: Draw a sprite vertical line of pixels.
 */
void DrawSpriteVerticalLine(int32_t i2, int32_t numPixels, uint32_t i4, uint8_t  * texture, uint8_t  * dest)
{
    uint8_t colorIndex;
    
	while (numPixels)
	{
		numPixels--;
        
		if (numPixels != 0)
		{
			
			i4 += tsmach_ecx;
            
			if (i4 < (i4 - tsmach_ecx)) 
                adder = tsmach_eax3;
            
			colorIndex = *texture;
            
			i2 += tsmach_eax1;
			if (i2 < (i2 - tsmach_eax1)) 
                texture++;
            
			texture += adder;
			
            //255 is the index of the transparent color: Do not draw it.
			if (colorIndex != 255)
			{
				uint16_t val;
				val = tspal[colorIndex];
				val |= (*dest)<<8;

				if (transrev) 
					val = ((val>>8)|(val<<8));

				colorIndex = transluc[val];

				*dest = colorIndex;
			}
            
            //Move down one pixel on the framebuffer
			dest += bytesperline;
		}

		
	}
} 
/* END---------------  SPRITE RENDERING METHOD (USED TO BE HIGHLY OPTIMIZED ASSEMBLY) ----------------------------*/
























/* ---------------  FLOOR/CEILING RENDERING METHOD (USED TO BE HIGHLY OPTIMIZED ASSEMBLY) ----------------------------*/

void settrans(int32_t type){
	transrev = type;
}

static uint8_t  * textureData;
static uint8_t  * mmach_asm3;
static int32_t mmach_asm1;
static int32_t mmach_asm2;

void mhline(uint8_t  * texture, int32_t i2, int32_t numPixels, int32_t i4, int32_t i5, uint8_t* dest)
{
    textureData = texture;
    mmach_asm3 = asm3;
    mmach_asm1 = asm1;
    mmach_asm2 = asm2;
    mhlineskipmodify(i2,numPixels>>16,i5,dest);
}


static uint8_t  mshift_al = 26;
static uint8_t  mshift_bl = 6;
void mhlineskipmodify( uint32_t i2, int32_t numPixels, int32_t i5, uint8_t* dest)
{
    uint32_t ebx;
    int32_t colorIndex;
    
    while (numPixels >= 0)
    {
	    ebx = i2 >> mshift_al;
	    ebx = shld (ebx, (uint32_t)i5, mshift_bl);
	    colorIndex = textureData[ebx];

        //Skip transparent color.
		if ((colorIndex&0xff) != 0xff){
            *dest = mmach_asm3[colorIndex];
        }
	    i2 += mmach_asm1;
	    i5 += mmach_asm2;
	    dest++;
	    numPixels--;

		
    }
}


void msethlineshift(int32_t i1, int32_t i2)
{
    i1 = 256-i1;
    mshift_al = (i1&0x1f);
    mshift_bl = (i2&0x1f);
} /* msethlineshift */


static uint8_t * tmach_eax;
static uint8_t * tmach_asm3;
static int32_t tmach_asm1;
static int32_t tmach_asm2;

void thline(uint8_t  * i1, int32_t i2, int32_t i3, int32_t i4, int32_t i5, uint8_t * i6)
{
    tmach_eax = i1;
    tmach_asm3 = asm3;
    tmach_asm1 = asm1;
    tmach_asm2 = asm2;
    thlineskipmodify(asm2,i2,i3,i4,i5,i6);
}

static uint8_t  tshift_al = 26;
static uint8_t  tshift_bl = 6;
void thlineskipmodify(int32_t i1, uint32_t i2, uint32_t i3, int32_t i4, int32_t i5, uint8_t * i6)
{
    uint32_t ebx;
    int counter = (i3>>16);
    while (counter >= 0)
    {
	    ebx = i2 >> tshift_al;
	    ebx = shld (ebx, (uint32_t)i5, tshift_bl);
	    i1 = tmach_eax[ebx];
	    if ((i1&0xff) != 0xff)
	    {
		    uint16_t val = tmach_asm3[i1];
		    val |= (*i6)<<8;

		    if (transrev) 
				val = ((val>>8)|(val<<8));

			*i6 = transluc[val];
	    }

	    i2 += tmach_asm1;
	    i5 += tmach_asm2;
	    i6++;
	    counter--;

		
    }
} 


void tsethlineshift(int32_t i1, int32_t i2)
{
    i1 = 256-i1;
    tshift_al = (i1&0x1f);
    tshift_bl = (i2&0x1f);
}




static intptr_t slopemach_ebx;
static int32_t slopemach_ecx;
static int32_t slopemach_edx;
static uint8_t  slopemach_ah1;
static uint8_t  slopemach_ah2;
static float asm2_f;
typedef union { unsigned int i; float f; } bitwisef2i;
void setupslopevlin(int32_t i1, intptr_t i2, int32_t i3)
{
    bitwisef2i c;
    slopemach_ebx = i2;
    slopemach_ecx = i3;
    slopemach_edx = (1<<(i1&0x1f)) - 1;
    slopemach_edx <<= ((i1&0x1f00)>>8);
    slopemach_ah1 = 32-((i1&0x1f00)>>8);
    slopemach_ah2 = (slopemach_ah1 - (i1&0x1f)) & 0x1f;
    c.f = asm2_f = (float)asm1;
    asm2 = c.i;
}

extern int32_t reciptable[2048];
extern int32_t globalx3, globaly3;
extern int32_t fpuasm;
#define low32(a) ((a&0xffffffff))
#define high32(a) ((int)(((__int64)a&(__int64)0xffffffff00000000)>>32))

//FCS: Render RENDER_SLOPPED_CEILING_AND_FLOOR
void slopevlin(intptr_t i1, uint32_t i2, int32_t i3, int32_t i4, int32_t i5, int32_t i6)
{
    bitwisef2i c;
    uint32_t ecx,eax,ebx,edx,esi,edi;
//This is so bad to cast asm3 to int then float :( !!!
    float a = (float)(int32_t) asm3 + asm2_f;
    i1 -= slopemach_ecx;
    esi = i5 + low32((__int64)globalx3 * (__int64)(i2<<3));
    edi = i6 + low32((__int64)globaly3 * (__int64)(i2<<3));
    ebx = i4;

	if (!RENDER_SLOPPED_CEILING_AND_FLOOR)
		return;

    do {
	    // -------------
	    // All this is calculating a fixed point approx. of 1/a
	    c.f = a;
	    fpuasm = eax = c.i;
	    edx = (((int32_t)eax) < 0) ? 0xffffffff : 0;
	    eax = eax << 1;
	    ecx = (eax>>24);	//  exponent
	    eax = ((eax&0xffe000)>>11);
	    ecx = ((ecx&0xffffff00)|((ecx-2)&0xff));
	    eax = reciptable[eax/4];
	    eax >>= (ecx&0x1f);
	    eax ^= edx;
	    // -------------
	    edx = i2;
	    i2 = eax;
	    eax -= edx;
	    ecx = low32((__int64)globalx3 * (__int64)eax);
	    eax = low32((__int64)globaly3 * (__int64)eax);
	    a += asm2_f;

	    asm4 = ebx;
	    ecx = ((ecx&0xffffff00)|(ebx&0xff));
	    if (ebx >= 8) ecx = ((ecx&0xffffff00)|8);

	    ebx = esi;
	    edx = edi;
	    while ((ecx&0xff))
	    {
		    ebx >>= slopemach_ah2;
		    esi += ecx;
		    edx >>= slopemach_ah1;
		    ebx &= slopemach_edx;
		    edi += eax;
		    i1 += slopemach_ecx;
		    edx = ((edx&0xffffff00)|((((uint8_t  *)(ebx+edx))[slopemach_ebx])));
		    ebx = *((uint32_t*)i3); // register trickery
		    i3 -= 4;
		    eax = ((eax&0xffffff00)|(*((uint8_t  *)(ebx+edx))));
		    ebx = esi;

			*((uint8_t  *)i1) = (eax&0xff);

		    edx = edi;
		    ecx = ((ecx&0xffffff00)|((ecx-1)&0xff));

			
	    }
	    ebx = asm4;
	    ebx -= 8;	// BITSOFPRECISIONPOW

		

    } while ((int32_t)ebx > 0);
}


/* END ---------------  FLOOR/CEILING RENDERING METHOD (USED TO BE HIGHLY OPTIMIZED ASSEMBLY) ----------------------------*/
